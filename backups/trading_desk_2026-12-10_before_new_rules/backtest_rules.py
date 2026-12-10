"""
Backtest Strategy 1's LIVE exit and gate rules on the walk-forward-selected trades, and store the result in mr_model.json
under "rules_backtest" (shown on the dashboard and in alerts). Does NOT retrain or change mr_model.txt.
  py backtest_rules.py          (after train_mr.py, which writes mr_training_setups.parquet)

Rules simulated (same as mr_lib.manage + the Fear & Greed gate in desk.py):
  entries   walk-forward-selected setups (ML score >= that year's threshold, confirmed, at a level), 2021+
  gate      skip longs if yesterday's Fear & Greed < 25, shorts if > 75 (alternative.me history)
  exit      fixed stop; at 12h close out if below entry; else close after 72h
  coin      one Strategy 1 trade per coin at a time, coin free again as soon as the trade closes
  costs     0.1% of price per round trip
"""
import json, sys
from pathlib import Path
import numpy as np, pandas as pd, requests
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
import mr_lib as M, train_mr as T


def fng_history():
    r = requests.get("https://api.alternative.me/fng/", params={"limit": 0, "format": "json"}, timeout=60); r.raise_for_status()
    d = pd.DataFrame(r.json()["data"]); d["date"] = pd.to_datetime(d.timestamp.astype(int), unit="s", utc=True)
    return d.assign(fng=d.value.astype(int))[["date", "fng"]].sort_values("date")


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
    gate = ((S.side == 1) & (S.fng < M.FNG_MIN_LONG)) | ((S.side == -1) & (S.fng > M.FNG_MAX_SHORT))
    S = S[~gate].copy()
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
    D = pd.DataFrame(keep, columns=["t", "coin", "R", "bars"]); x = D.R; w, ls = x[x > 0], x[x <= 0]; eq = x.cumsum()
    stats = dict(trades=int(len(D)), per_year=round(len(D) / D.t.dt.year.nunique(), 1), profit_factor=round(w.sum() / -ls.sum(), 2),
                 win_rate=round(len(w) / len(D), 3), avg_win_R=round(w.mean(), 2), avg_loss_R=round(ls.mean(), 2), expectancy_R=round(x.mean(), 3),
                 max_drawdown_R=round(float((eq - eq.cummax()).min()), 1), avg_hold_h=round(float(D.bars.mean() / 4), 1),
                 by_year={int(y): round(float(g.R.sum()), 1) for y, g in D.groupby(D.t.dt.year)},
                 rules="12h time stop + Fear & Greed gate (25/75, yesterday's print), coin free on exit, 0.1% costs",
                 note="Rules chosen after looking at 2021-26 results: expect less live. Paper-trade first.")
    mj = json.load(open(HERE / "mr_model.json")); mj["rules_backtest"] = stats
    json.dump(mj, open(HERE / "mr_model.json", "w"), indent=1)
    print("rules_backtest:", json.dumps(stats))


if __name__ == "__main__":
    main()
