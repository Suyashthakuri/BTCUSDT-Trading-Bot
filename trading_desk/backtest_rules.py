"""
Backtest Strategy 1's LIVE exit and gate rules on the walk-forward-selected trades, and store the result in mr_model.json
under "rules_backtest" (shown on the dashboard and in alerts). Does NOT retrain or change mr_model.txt.
  py backtest_rules.py          (after train_mr.py, which writes mr_training_setups.parquet)

Rules simulated (same as mr_lib.manage + mr_lib.blocks as used in desk.py):
  entries   walk-forward-selected setups (ML score >= that year's threshold, confirmed, at a level), 2021+
  depth     skip if the W/M is MIN_DEPTH_ATR (2.5) ATR deep or less
  crowding  skip if Binance top-trader accounts lean with the trade: z-score of the log top-trader account long/short ratio
            vs its own 30 days (5m data, usable 5 minutes after its stamp) x side >= POS_MAX_Z (0.5). Missing data passes.
  gate      when mr_lib.FNG_GATE is on (it is; option B had it off for part of 11 Dec 2026): skip longs if yesterday's Fear & Greed < 35, shorts if > 65
  value     skip longs whose entry is above the value-area high, shorts whose entry is below the value-area low, of the
            7 full UTC days before the setup's day (vp_lib.week_va: the same code desk.py runs live). Missing data passes.
            History: 1-minute bars for BTC; the ETH/SOL history files hold 5-minute bars (live uses 1-minute bars).
  exit      fixed stop; at 12h close out if below entry; else close after 72h
  coin      one Strategy 1 trade per coin at a time, coin free again as soon as the trade closes
  costs     0.1% of price per round trip
"""
import json, sys
from pathlib import Path
import numpy as np, pandas as pd, requests
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
import mr_lib as M, train_mr as T, vp_lib as VP


def week_va_pos(S):
    """Each setup's entry against the 7-day value area (as in desk.py): 0 = at the near edge, 1 = at the far edge, NaN = no data."""
    out = np.full(len(S), np.nan)
    for coin in S.coin.unique():
        d = pd.read_parquet(T.P / f"{T.PRE[coin]}futures_klines_1m.parquet", columns=["date", "high", "low", "volume"])
        d = d.drop_duplicates("date").sort_values("date")
        t = d.date.values.astype("datetime64[s]").astype(np.int64).astype(float)
        h, l, v = (d[k].values.astype(float) for k in ("high", "low", "volume"))
        bar_s = float(np.median(np.diff(t[:1000]))); cache = {}
        for i in np.flatnonzero((S.coin == coin).values):
            day = int(S.t.iloc[i].timestamp() // VP.DAY_S)
            wva = VP.week_va(t, h, l, v, day - 1, bar_s=bar_s, cache=cache)
            if wva is not None: out[i] = VP.position(float(S.entry.iloc[i]), int(S.side.iloc[i]), wva)
    return out


def fng_history():
    r = requests.get("https://api.alternative.me/fng/", params={"limit": 0, "format": "json"}, timeout=60); r.raise_for_status()
    d = pd.DataFrame(r.json()["data"]); d["date"] = pd.to_datetime(d.timestamp.astype(int), unit="s", utc=True)
    return d.assign(fng=d.value.astype(int))[["date", "fng"]].sort_values("date")


def positioning_z(coin):
    """Top-trader ACCOUNT long/short ratio as a z-score vs its own last 30 days (the live rule's input), stamped when usable."""
    m = pd.read_parquet(T.P / f"{T.PRE[coin]}metrics.parquet", columns=["date", "count_toptrader_long_short_ratio"])
    m = m.drop_duplicates("date").set_index("date").sort_index()
    x = np.log(m.count_toptrader_long_short_ratio.clip(lower=1e-6))
    z = (x - x.rolling(8640, min_periods=2000).mean()) / x.rolling(8640, min_periods=2000).std()
    z.index = z.index + pd.Timedelta(minutes=5)                                     # a 5m value is usable 5 minutes after its stamp
    return z.rename("pos_z").dropna()


def sim(o, h, l, c, e, side, stop, R_pct):
    if side == -1: o, h, l, c = -o, -l, -h, -c
    en = c[e]; st = stop * side; R = en - st; cost = M.COST * 100 / R_pct
    if R <= 0 or e + M.HOLD_BARS >= len(c): return None
    for j in range(e + 1, e + M.HOLD_BARS + 1):
        k = j - e
        if o[j] <= st: return (o[j] - en) / R - cost, k
        if l[j] <= st: return (st - en) / R - cost, k
        if k == M.TIME_STOP_BARS and (c[j] - en) / R < M.TIME_STOP_MIN_R: return (c[j] - en) / R - cost, k
    return (c[e + M.HOLD_BARS] - en) / R - cost, M.HOLD_BARS


def main():
    ev = pd.read_parquet(HERE / "mr_training_setups.parquet")
    S = ev[ev.score.notna() & ev.at_level & (ev.kind == "confirmed") & (ev.score >= ev.thr)].sort_values("t").reset_index(drop=True)
    f = fng_history(); f["date"] = f.date + pd.Timedelta(days=1)                     # yesterday's print only
    S["tc"] = S.t + pd.Timedelta(minutes=15)
    S = pd.merge_asof(S, f.rename(columns={"date": "tc"}), on="tc", direction="backward")
    parts = []
    for coin, g in S.groupby("coin"):
        z = positioning_z(coin); z = z.rename_axis("tc").reset_index()
        z["tc"] = z.tc.astype(g.tc.dtype)
        parts.append(pd.merge_asof(g.sort_values("tc"), z, on="tc", direction="backward", tolerance=pd.Timedelta("1h")))
    S = pd.concat(parts).sort_values("t").reset_index(drop=True)
    gate = (((S.side == 1) & (S.fng < M.FNG_MIN_LONG)) | ((S.side == -1) & (S.fng > M.FNG_MAX_SHORT))) & M.FNG_GATE
    crowded = S.pos_z * S.side >= M.POS_MAX_Z                                       # missing positioning -> NaN -> passes
    shallow = S.D_atr <= M.MIN_DEPTH_ATR
    S["va_pos"] = week_va_pos(S)
    value = S.va_pos > 1                                                             # missing value area -> NaN -> passes
    print(f"setups {len(S)}: Fear & Greed gate removes {int(gate.sum())}, crowded positioning {int(crowded.sum())}, shallow {int(shallow.sum())}, "
          f"beyond the 7-day value area {int(value.sum())}; positioning missing for {int(S.pos_z.isna().sum())}, value area for {int(S.va_pos.isna().sum())}")
    S = S[~gate & ~crowded & ~shallow & ~value].copy()
    res = []
    for coin in S.coin.unique():
        b = T.load(coin); o, h, l, c = (b[k].values for k in ("open", "high", "low", "close"))
        for r in S[S.coin == coin].itertuples():
            x = sim(o, h, l, c, int(r.e), r.side, r.stop, r.R_pct)
            if x: res.append((r.t, coin, x[0], x[1]))
    res.sort(); busy = {}; keep = []
    for t, coin, R, k in res:
        if coin in busy and t < busy[coin]: continue
        keep.append((t, coin, R, k)); busy[coin] = t + pd.Timedelta(minutes=15 * k)
    D = pd.DataFrame(keep, columns=["t", "coin", "R", "bars"]); x = D.R; w, ls = x[x > 0], x[x <= 0]; eq = x.cumsum(); yr = D.t.dt.year

    def pf(m): return round(float(x[m & (x > 0)].sum() / -x[m & (x <= 0)].sum()), 2)
    stats = dict(trades=int(len(D)), per_year=round(len(D) / D.t.dt.year.nunique(), 1), profit_factor=round(w.sum() / -ls.sum(), 2),
                 win_rate=round(len(w) / len(D), 3), avg_win_R=round(w.mean(), 2), avg_loss_R=round(ls.mean(), 2), expectancy_R=round(x.mean(), 3),
                 max_drawdown_R=round(float((eq - eq.cummax()).min()), 1), avg_hold_h=round(float(D.bars.mean() / 4), 1),
                 by_year={int(y): round(float(g.R.sum()), 1) for y, g in D.groupby(D.t.dt.year)},
                 per_week=round(len(D) / ((D.t.max() - pd.Timestamp("2021-01-01", tz="UTC")).days / 7), 2),
                 pf_2021_24=pf(yr <= 2024), pf_2025_26=pf(yr >= 2025),
                 rules=(f"model top 20% + W/M depth > {M.MIN_DEPTH_ATR} ATR + skip crowded positioning (top-trader z x side >= {M.POS_MAX_Z}) + "
                        + (f"Fear & Greed gate ({M.FNG_MIN_LONG}/{M.FNG_MAX_SHORT}, yesterday's print) + " if M.FNG_GATE else "no Fear & Greed gate (option B) + ") + f"skip longs above / shorts below the 7-day value area + "
                        f"12h time stop + 72h exit, coin free on exit, 0.1% costs"),
                 note="Filters chosen after looking at 2021-26 results: expect less live. Paper-trade first.")
    mj = json.load(open(HERE / "mr_model.json")); mj["rules_backtest"] = stats
    json.dump(mj, open(HERE / "mr_model.json", "w"), indent=1)
    print("rules_backtest:", json.dumps(stats))


if __name__ == "__main__":
    main()
