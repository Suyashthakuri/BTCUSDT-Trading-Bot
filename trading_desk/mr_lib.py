"""
STRATEGY 1 - MEAN REVERSION (W / M at the previous-day or previous-week low / high)

Rules (the "recommended" set, switched on 10 Dec 2026):
  pattern   15m bars. 1st swing low (lowest of +-3 bars) touches or slightly sweeps the previous-day low or previous-week low
            (within level - 1.5 ATR .. level + 0.5 ATR). A 2nd swing low 1-16h later, no lower low in between,
            W height D = neckline - lower low >= 1.5 ATR, the two lows within 0.35 D of each other.
            M at the previous-day / previous-week high is the mirror image (short).
  entry     CONFIRMED only: the first 15m close through the neckline within 8h after the 2nd low is confirmed.
  filter    the ML model (mr_model.txt) must score the setup in its top 20% (threshold stored in mr_model.json).
  depth     skip shallow patterns: the W/M height D must be MORE than 2.5 ATR.
  crowding  POSITIONING: Binance top-trader ACCOUNT long/short ratio vs its 30-day norm (z-score of the log ratio).
            Skip if it leans WITH the trade by 0.5 or more (z x side >= 0.5): the crowd is already in. Missing data passes.
  regime    FEAR & GREED (yesterday's print): no longs below 35, no shorts above 65. (Option B switched this off for part of
            11 Dec 2026; reverted the same day for option C. FNG_GATE = False would switch it off.)
  coins     BTC, ETH and SOL only (desk.S1_COINS). On BNB, XRP, DOGE, LINK and AVAX the backtest profit factor was 1.0-1.45.
  value     7-DAY VALUE AREA (volume profile of the 7 full UTC days before the setup's day, vp_lib.week_va; added 10 Dec 2026):
            skip a long when the entry is above that value area's high (VAH), a short when it is below its low (VAL).
            Those trades lost in the backtest (profit factor 0.70). No value area (data problem) passes.
  stop      0.1 ATR beyond the lower of the two lows (higher of the two highs for an M). Fixed: it never moves.
  exit      no target. TIME STOP: if the trade is below entry 12h after entry (15m close), close at market.
            Otherwise hold until the stop is hit or 72h have passed, then close at market.
  size      0.25% account risk (paper-trade first), one Strategy 1 trade per coin at a time (the coin is free again as soon as a trade closes).
ATR = mean true range of the last 56 15m bars (14h). Previous week = Monday 00:00 to Sunday 24:00 UTC.
Model walk-forward (out-of-sample 2021-2026, 72h exit, no filters): written by train_mr.py into mr_model.json ("walk_forward").
These rules on the walk-forward trades: backtest_rules.py -> mr_model.json "rules_backtest": 350 trades (1.1 a week),
profit factor 2.20 (2021-24 2.21, 2025-26 2.19), +215R, worst drawdown -12R. Without the Fear & Greed gate (option B, reverted):
648 trades (2.1 a week), profit factor 1.54 (1.52 / 1.60), +189R, worst drawdown -30R.
The previous rules (Fear & Greed 25/75, positioning as a paper flag, no depth rule): 989 trades, PF 1.29, worst drawdown -41R.
The depth, positioning, 35/65 and value-area rules were chosen after looking at the 2021-26 data, so expect less live. Paper-trade it.
"""
import json, time
from pathlib import Path
import numpy as np, pandas as pd
import requests

HOLD_BARS = 288           # 72h of 15m bars
TIME_STOP_BARS = 48       # 12h: exit if the trade is below entry at this 15m close
TIME_STOP_MIN_R = 0.0
FNG_GATE = True           # Fear & Greed blocks trades (False = information only, as under the reverted option B)
FNG_MIN_LONG, FNG_MAX_SHORT = 35, 65     # no longs below 35, no shorts above 65 (yesterday's print)
POS_MAX_Z = 0.5           # skip when top-trader accounts lean WITH the trade by this z-score or more (vs their 30-day norm)
MIN_DEPTH_ATR = 2.5       # skip when the W/M height (neckline to the lower low) is this many ATR or less
COST = 0.001              # 0.1% of price per round trip
RISK = "0.25% of account (paper-trade first)"
FEATS = ["side", "kind_c", "coin_c", "at_level", "is_pdl", "is_pwl", "D_atr", "sym", "gap_bars", "R_atr", "R_pct", "sweep_pdl", "sweep_pwl",
         "room_pdh", "room_pwh", "to_neck", "atr_pct", "atr_regime", "ret4h", "ret24h", "ret3d", "ret7d", "pos7d", "ema_dist",
         "vol_L2_L1", "dl_L1", "dl_L2", "cvd_p1p2", "cvd_div", "dl_entry", "vol_entry", "funding", "oi_chg24", "hour", "wd"]
COIN_C = {"BTC": 0, "ETH": 1, "SOL": 2}


def backtest_text(s):
    if not s: return ""
    return (f"Backtest 2021-26 with these rules: profit factor {s['profit_factor']}, win rate {s['win_rate']:.0%}, "
            f"avg win {s['avg_win_R']:+.1f}R / avg loss {s['avg_loss_R']:.1f}R, worst drawdown {s['max_drawdown_R']:.0f}R.")


# ---------------- Fear & Greed gate ----------------
_FNG = {"at": 0, "data": None}


def fear_greed():
    """Yesterday's alternative.me Fear & Greed print (the gate uses yesterday's value, as in the backtest). Cached 1h.
    Returns {"value", "class", "date", "today"} or None if unavailable (then the gate is off and the alert says so)."""
    if _FNG["data"] and time.time() - _FNG["at"] < 3600: return _FNG["data"]
    try:
        r = requests.get("https://api.alternative.me/fng/", params={"limit": 3, "format": "json"}, timeout=20); r.raise_for_status()
        rows = sorted(({"date": pd.Timestamp(int(x["timestamp"]), unit="s", tz="UTC"), "value": int(x["value"]), "class": x["value_classification"]}
                       for x in r.json()["data"]), key=lambda x: x["date"])
        today = pd.Timestamp.now(tz="UTC").floor("D")
        y = [x for x in rows if x["date"] <= today - pd.Timedelta(days=1)]
        if not y: return _FNG["data"]
        d = {"value": y[-1]["value"], "class": y[-1]["class"], "date": str(y[-1]["date"].date()),
             "today": rows[-1]["value"] if rows[-1]["date"] >= today else None}
        _FNG.update(at=time.time(), data=d); return d
    except Exception:
        return _FNG["data"]


def fng_block(side, fng):
    """Reason text if the Fear & Greed gate blocks this side, else None."""
    if not FNG_GATE or not fng: return None
    if side == 1 and fng["value"] < FNG_MIN_LONG: return f"Fear & Greed {fng['value']} ({fng['class']}) is below {FNG_MIN_LONG}: no longs"
    if side == -1 and fng["value"] > FNG_MAX_SHORT: return f"Fear & Greed {fng['value']} ({fng['class']}) is above {FNG_MAX_SHORT}: no shorts"
    return None


# ---------------- positioning rule ----------------
def positioning(RA, sym):
    """Binance top-trader ACCOUNT long/short ratio now and its z-score vs the last 30 days (hourly samples; the API keeps 30 days),
    plus the global account and top-trader position ratios for the local log."""
    rows, end = [], None
    for _ in range(3):
        p = {"symbol": sym, "period": "1h", "limit": 500}
        if end: p["endTime"] = end
        chunk = RA.get("/futures/data/topLongShortAccountRatio", p)
        if not chunk: break
        rows = chunk + rows; end = int(chunk[0]["timestamp"]) - 1
        if len(chunk) < 500: break
    hist = pd.Series([float(r["longShortRatio"]) for r in rows], index=pd.to_datetime([int(r["timestamp"]) for r in rows], unit="ms", utc=True))
    hist = hist[~hist.index.duplicated()].sort_index()
    hist = hist[hist.index >= hist.index[-1] - pd.Timedelta(days=30)]
    now = RA.get("/futures/data/topLongShortAccountRatio", {"symbol": sym, "period": "5m", "limit": 1})
    glob = RA.get("/futures/data/globalLongShortAccountRatio", {"symbol": sym, "period": "5m", "limit": 1})
    tpos = RA.get("/futures/data/topLongShortPositionRatio", {"symbol": sym, "period": "5m", "limit": 1})
    cur = float(now[-1]["longShortRatio"]); lh = np.log(hist.values)
    z = float((np.log(cur) - lh.mean()) / lh.std()) if len(lh) >= 240 and lh.std() > 0 else None   # needs >= 10 days of history
    return {"t": str(pd.Timestamp(int(now[-1]["timestamp"]), unit="ms", tz="UTC")), "top_acc": cur, "z30": z, "days": round(len(hist) / 24, 1),
            "global_acc": float(glob[-1]["longShortRatio"]) if glob else None, "top_pos": float(tpos[-1]["longShortRatio"]) if tpos else None}


def pos_block(side, p):
    """Positioning rule: reason text if top-trader accounts lean WITH this trade by POS_MAX_Z or more vs their 30-day norm, else None.
    No positioning data (API failure, too little history) passes, as missing data did in the backtest."""
    if not p or p.get("z30") is None: return None
    if p["z30"] * side >= POS_MAX_Z:
        return (f"top-trader accounts already lean {'long' if side > 0 else 'short'} (z {p['z30']:+.1f} vs their 30-day norm; "
                f"{'longs' if side > 0 else 'shorts'} are skipped at {'+' if side > 0 else '-'}{POS_MAX_Z} or beyond)")
    return None


def depth_block(side, d_atr):
    """Depth rule: reason text if the W/M is MIN_DEPTH_ATR deep or less, else None."""
    if d_atr is None or not np.isfinite(d_atr) or d_atr > MIN_DEPTH_ATR: return None
    return f"the {'W' if side > 0 else 'M'} is shallow: {d_atr:.1f} ATR deep (needs more than {MIN_DEPTH_ATR})"


def va_block(side, price, wva, fmt=None):
    """Value-area rule: reason text if the entry is beyond the FAR edge of the 7-day value area (a long above its VAH, a short below
    its VAL), else None. wva = (VAL, POC, VAH) from vp_lib.week_va; None (no data) passes."""
    if wva is None or price is None: return None
    fmt = fmt or (lambda x: f"{x:,.2f}")
    VAL, POC, VAH = wva
    if side == 1 and price > VAH:
        return f"price {fmt(price)} is above the 7-day value area high {fmt(VAH)}: longs are skipped above it"
    if side == -1 and price < VAL:
        return f"price {fmt(price)} is below the 7-day value area low {fmt(VAL)}: shorts are skipped below it"
    return None


def blocks(side, fng, posn, d_atr, price=None, wva=None, fmt=None):
    """Every rule that blocks this setup, as {short label: reason}. Empty = allowed."""
    out = {"F&G": fng_block(side, fng), "crowded": pos_block(side, posn), "shallow": depth_block(side, d_atr),
           "value area": va_block(side, price, wva, fmt)}
    return {k: v for k, v in out.items() if v}


def levels(b):
    d = b.resample("1D").agg({"high": "max", "low": "min"})
    w = b.resample("W-MON", label="left", closed="left").agg({"high": "max", "low": "min"})   # weeks Mon 00:00 - Sun 24:00 UTC, labelled by their Monday
    pdv = d.shift(1).reindex(b.index, method="ffill"); pwv = w.shift(1).reindex(b.index, method="ffill")
    return pdv.low.values, pdv.high.values, pwv.low.values, pwv.high.values


def detect(b, coin, first=1400, live=False):
    """b: 15m bars (UTC index) with open, high, low, close, volume, taker_buy_volume, funding, oi.
    Returns (events, pending). Each event: features + kind + entry bar index 'e' + real-price entry/stop/neckline.
    first: earliest bar index a 1st low may sit at (needs ~14 days of history before it).
    live: also return W/M patterns still waiting for the neckline close (pending)."""
    idx = b.index
    PDL, PDH, PWL, PWH = levels(b)
    tr = np.maximum(b.high - b.low, np.maximum(abs(b.high - b.close.shift()), abs(b.low - b.close.shift())))
    atr = tr.rolling(56).mean().values; atr_long = tr.rolling(96 * 14).mean().values
    vol = b.volume.values; vma = b.volume.rolling(96).mean().values
    delta = (2 * b.taker_buy_volume - b.volume).values
    fund = b.funding.values; oi = b.oi.values
    hour = idx.hour.values; wd = idx.weekday.values
    rows, pending = [], []
    for side in (1, -1):
        if side == 1:
            h, l, c, dl = b.high.values, b.low.values, b.close.values, delta
            LO, HI = (PDL, PWL), (PDH, PWH)
        else:
            h, l, c, dl = -b.low.values, -b.high.values, -b.close.values, -delta
            LO, HI = (-PDH, -PWH), (-PDL, -PWL)
        n = len(c)
        cs = pd.Series(c); hh = pd.Series(h); ll = pd.Series(l)
        ret = {H: cs.pct_change(H).values for H in (16, 96, 288, 672)}
        h7, l7 = hh.rolling(672).max().values, ll.rolling(672).min().values
        ema = cs.ewm(span=800).mean().values
        cvd = np.cumsum(np.nan_to_num(dl))
        piv = np.where(l == ll.rolling(7, center=True).min().values)[0]

        def feats(e, p1, p2, lo, N, D, a, tag, kind, stop):
            R = c[e] - stop
            f = dict(coin=coin, side=side, kind=kind, lvl=tag, t=idx[e], e=int(e), at_level=tag != "none", t_p1=idx[p1], t_p2=idx[p2],
                     entry=c[e] * side, stop=stop * side, neck=N * side, low=lo * side, atr=a,
                     is_pdl="PDL" in tag, is_pwl="PWL" in tag,
                     D_atr=D / a, sym=(l[p2] - l[p1]) / D, gap_bars=p2 - p1, R_atr=R / a, R_pct=R / abs(c[e]) * 100,
                     sweep_pdl=(LO[0][e] - lo) / a, sweep_pwl=(LO[1][e] - lo) / a,
                     room_pdh=(HI[0][e] - c[e]) / R, room_pwh=(HI[1][e] - c[e]) / R, to_neck=(N - c[e]) / R,
                     atr_pct=a / abs(c[e]) * 100, atr_regime=a / atr_long[e] if atr_long[e] else np.nan,
                     ret4h=ret[16][e] * side, ret24h=ret[96][e] * side, ret3d=ret[288][e] * side, ret7d=ret[672][e] * side,
                     pos7d=(c[e] - l7[e]) / (h7[e] - l7[e]) if h7[e] > l7[e] else np.nan,
                     ema_dist=(c[e] - ema[e]) / a,
                     vol_L2_L1=vol[p2 - 2:p2 + 3].sum() / max(vol[p1 - 2:p1 + 3].sum(), 1e-9),
                     dl_L1=dl[p1 - 4:p1 + 1].sum() / max(vol[p1 - 4:p1 + 1].sum(), 1e-9),
                     dl_L2=dl[p2 - 4:p2 + 1].sum() / max(vol[p2 - 4:p2 + 1].sum(), 1e-9),
                     cvd_p1p2=(cvd[p2] - cvd[p1]) / max(vol[p1:p2 + 1].sum(), 1e-9),
                     dl_entry=dl[e - 3:e + 1].sum() / max(vol[e - 3:e + 1].sum(), 1e-9),
                     vol_entry=vol[e - 3:e + 1].mean() / vma[e] if vma[e] else np.nan,
                     funding=fund[e] * side * 1e4,
                     oi_chg24=(oi[e] / oi[e - 96] - 1) * 100 if e >= 96 and oi[e - 96] > 0 else np.nan,
                     hour=hour[e], wd=wd[e])
            f["cvd_div"] = f["dl_L2"] - f["dl_L1"]
            f["kind_c"] = int(kind == "confirmed"); f["coin_c"] = COIN_C[coin]
            rows.append(f)

        for i_, p1 in enumerate(piv):
            if p1 < first or np.isnan(atr[p1]): continue
            a = atr[p1]; L1 = l[p1]; tag = None
            for nm, lv in (("PDL", LO[0][p1]), ("PWL", LO[1][p1])):
                if lv - 1.5 * a <= L1 <= lv + 0.5 * a: tag = nm if tag is None else tag + "+" + nm
            far = all(abs(L1 - lv) > 3 * a for lv in (LO[0][p1], LO[1][p1], HI[0][p1], HI[1][p1]))
            if tag is None and not far: continue
            tag = tag or "none"
            for p2 in piv[i_ + 1:]:
                if p2 - p1 > 64: break
                if p2 - p1 < 4: continue
                lo = min(L1, l[p2])
                if l[p1 + 1:p2].min() < lo: break
                N = h[p1:p2 + 1].max(); D = N - lo
                if D < 1.5 * a or abs(l[p2] - L1) > 0.35 * D: continue
                stop = lo - 0.1 * a; e = p2 + 3
                if e > n - 1 or l[p2 + 1:e + 1].min() < lo: break
                if c[e] < N: feats(e, p1, p2, lo, N, D, a, tag, "aggressive", stop)
                done = False
                for e2 in range(e + 1, e + 33):
                    if e2 > n - 1: break
                    if l[e2] <= stop: done = True; break
                    if c[e2] > N: feats(e2, p1, p2, lo, N, D, a, tag, "confirmed", stop); done = True; break
                if live and not done and e + 32 > n - 1 and tag != "none":
                    pending.append(dict(coin=coin, side=side, lvl=tag, t_p1=str(idx[p1]), t_p2=str(idx[p2]), neck=float(N * side),
                                        stop=float(stop * side), low=float(lo * side), D_atr=float(D / a),
                                        expires=str(idx[e] + pd.Timedelta(minutes=15 * 33))))
                break
    return rows, pending


def hold72(b, e, side, stop):
    """Result (gross R) of the 72h-hold exit for a trade entered at the close of bar e. Used for training labels."""
    if side == 1: h, l, c = b.high.values, b.low.values, b.close.values
    else: h, l, c = -b.low.values, -b.high.values, -b.close.values
    st = stop * side; entry = c[e]; R = entry - st
    H, L, C = h[e + 1:e + 1 + HOLD_BARS], l[e + 1:e + 1 + HOLD_BARS], c[e + 1:e + 1 + HOLD_BARS]
    if R <= 0 or len(C) < HOLD_BARS: return None
    hit = np.where(L <= st)[0]
    if len(hit):
        j = hit[0]; px = min(st, H[j]) if j else st
    else:
        px = C[-1]
    return (px - entry) / R


# ---------------- live ----------------
def live_bars(RA, sym, bars=3000):
    """Closed 15m futures bars plus funding and open-interest value, matching the training data."""
    df = RA.closed(RA.to_df(RA.klines(sym, "/fapi/v1/klines", "15m", bars)))
    fr = RA.get("/fapi/v1/fundingRate", {"symbol": sym, "limit": 200})
    fs = pd.Series([float(r["fundingRate"]) for r in fr], index=pd.to_datetime([int(r["fundingTime"]) for r in fr], unit="ms", utc=True))
    fs = fs[~fs.index.duplicated()].sort_index()
    df["funding"] = fs.reindex(df.index.union(fs.index)).ffill().reindex(df.index)
    try:
        oi = RA.get("/futures/data/openInterestHist", {"symbol": sym, "period": "15m", "limit": 200})
        os_ = pd.Series([float(r["sumOpenInterestValue"]) for r in oi], index=pd.to_datetime([int(r["timestamp"]) for r in oi], unit="ms", utc=True))
        os_ = os_[~os_.index.duplicated()].sort_index()
        df["oi"] = os_.reindex(df.index.union(os_.index)).ffill(limit=4).reindex(df.index)
    except Exception:
        df["oi"] = np.nan
    return df


def manage(pos, df):
    """Walk closed 15m bars since the last update: fixed stop, 12h time stop (below entry -> out), 72h time exit.
    Returns (pos or None if closed, exit info)."""
    s = pos["side"]
    for t, b in df[df.index > pd.Timestamp(pos["updated_to"])].iterrows():
        pos["bars"] += 1; px = None; why = "stop hit"
        if s == 1:
            if b.open <= pos["stop"]: px = b.open
            elif b.low <= pos["stop"]: px = pos["stop"]
        else:
            if b.open >= pos["stop"]: px = b.open
            elif b.high >= pos["stop"]: px = pos["stop"]
        if px is None and pos["bars"] == TIME_STOP_BARS and s * (b.close / pos["entry"] - 1) / pos["risk_pct"] < TIME_STOP_MIN_R:
            px = b.close; why = "12h time stop: still losing at the 12h check"
        if px is None and pos["bars"] >= HOLD_BARS: px = b.close; why = "72h time exit"
        pos["updated_to"] = str(t); pos["last"] = float(b.close)
        if px is not None:
            R = s * (px / pos["entry"] - 1) / pos["risk_pct"] - COST / pos["risk_pct"]
            pos.update(exit=float(px), exit_time=str(t + pd.Timedelta(minutes=15)), R=float(R), why=why)
            return None, pos
    pos["R_now"] = s * (pos["last"] / pos["entry"] - 1) / pos["risk_pct"]
    return pos, None
