"""
TRADING DESK - live signals for BTC, ETH, SOL (all three parts below) and BNB, XRP, DOGE, LINK, AVAX (Strategy 2 only), USDT-M
perpetuals, with a dashboard you open inside VS Code.

What it does (runs every 15 minutes, models run at each hour close). Three things:
  1 RANGES   (BTC, ETH, SOL) the range model defines the active range (narrowest 0.6-5% wide with >= 80% hold probability) and alerts
             when a 15m candle closes beyond it (breakout of the range).
  2 STRATEGY 1 - MEAN REVERSION (BTC, ETH, SOL; mr_lib.py, mr_model.txt): at each 15m close, a W at the previous-day / previous-week low
             (or an M at the high) whose neckline just broke, scored by its own ML model (top 20%). Skipped when the pattern
             is 2.5 ATR deep or less, when top-trader accounts already lean the same way (z >= 0.5 vs 30 days), when yesterday's
             Fear & Greed is below 35 (longs) / above 65 (shorts), and for longs above the 7-day value area high (shorts below its
             low). Fixed stop beyond the lows, no target, out at 12h if still below entry, else exit after 72h.
             Paper-trade first, 0.25% risk.
  3 STRATEGY 2 - BREAKOUTS (all 8 coins)   the ML breakout strategy: at each 1h close it checks for a fresh break of the 24h / 3-day / 7-day,
             previous-day, previous-week or Asia high/low and scores it. When the score is in the coin's top 20% and the
             filters pass (30-day move not 10%+ against the trade, volatility under 1.2x its 90-day norm, Fear & Greed not below
             35 for longs / above 65 for shorts, price already outside yesterday's value area in the breakout direction) it tells
             you to TAKE THE TRADE:
             side, entry, stop (1.5 x ATR), trailing stop (5 x ATR, updated hourly), a 24h check (out unless +0.5R) and max
             hold 72h. It then follows the trade and tells you when it's closed and the result in R.
  Rules: the 10 Dec 2026 "recommended" set + the two value-area rules, all filters on, and "option C" (11 Dec 2026): Strategy 2
  also runs on BNB, XRP, DOGE, LINK and AVAX (scored by the same model, which was trained on BTC/ETH/SOL only). Backtest Jul 2021 -
  Nov 2026, with Strategy 2 taking each coin's top 20% of scores (since 11 Dec 2026; top 20% before): about 7.0 trades a week,
  profit factor 1.93 combined, average month +7.8%, worst month -15.2% (top 20%: 5.8 a week, 2.01, +7.2%, -14.2%; 3 coins only:
  2.7 a week, 2.45, +5.9%, -6.9%). Option B (Fear & Greed / volatility filters off, 11 Dec) was tried and reverted the same day.
  DASHBOARD  http://localhost:8765  - open it in VS Code: Ctrl+Shift+P -> "Simple Browser: Show" -> paste the address.
             The chart can also show a volume profile (visible range or daily) from Binance 1-minute futures volume.
             The two value-area rules use the same method (vp_lib.py) on the same bars.

Run:   python desk.py                       (all eight coins)
       python desk.py --coins BTCUSDT ETHUSDT   (only some)
Sizing: every trade alert gives the coin quantity for $1,000 per 1R (full-size Strategy 2; Strategy 1 a quarter of that).
       python desk.py --usd-per-r 500       (change the dollar amount)
Telegram (optional): set TELEGRAM_TOKEN and TELEGRAM_CHAT_ID environment variables.
Output folder: <your user folder>/trading_desk  (alerts.log, signals.csv, charts, state)
"""
import argparse, json, os, sys, threading, time, functools
from datetime import datetime, timezone, timedelta
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path

import numpy as np
import pandas as pd
import requests

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import range_alerts as RA
import bo_lib as BL
import mr_lib as MR
import vp_lib as VP

SPOT = "https://api.binance.com"
SYD = "Australia/Sydney"
STRONG_RANGE_WARNING = ("Caution: this breaks a range the range model rated strong. In 2022-26 such breakouts mostly failed "
                        "(11 trades, profit factor 0.4). Consider skipping or half size.")
# ---------------- position sizing in dollars (alerts only; the desk never places orders) ----------------
USD_PER_R = 1000.0        # a full-size Strategy 2 trade: about $1,000 lost if the stop is hit, about $1,000 made per +1R. --usd-per-r changes it
S1_SIZE = 0.25            # Strategy 1 at a quarter of that (it was tested at 0.25% risk vs 1% for Strategy 2)
FEE_RT = 0.001            # Binance taker fee 0.05% in + 0.05% out, as a share of the position value (estimate shown in the alert)
LOT = {}                  # symbol -> (step, min qty) from Binance exchangeInfo (MARKET_LOT_SIZE), loaded at start


def load_lots(coins):
    try:
        for x in RA.get("/fapi/v1/exchangeInfo", {})["symbols"]:
            if x["symbol"] in coins:
                m = {k["filterType"]: k for k in x["filters"]}["MARKET_LOT_SIZE"]
                LOT[x["symbol"]] = (float(m["stepSize"]), float(m["minQty"]))
    except Exception as e:
        print(f"position sizing: could not load Binance lot sizes ({e}); quantities are rounded to 3 decimals")


def sizing(sym, entry, stop, usd):
    """Quantity so that the stop costs about `usd` (before fees), rounded DOWN to Binance's step. Returns a dict for alerts and state."""
    step, mn = LOT.get(sym, (0.001, 0.001))
    dec = max(0, len(f"{step:.10f}".rstrip("0").split(".")[1])) if step < 1 else 0
    raw = usd / abs(entry - stop)
    qty = (raw // step) * step
    qty = round(qty, dec)
    if qty < mn: qty = 0.0
    risk_usd = qty * abs(entry - stop); value = qty * entry
    return {"qty": qty, "qty_txt": f"{qty:,.{dec}f}", "coin": sym.replace("USDT", ""), "value": value, "risk_usd": risk_usd,
            "fees": value * FEE_RT, "usd_per_R": risk_usd, "target_usd": usd}


def size_lines(sz):
    """Alert text for a sizing() result."""
    if sz["qty"] <= 0:
        return f"Position size: ${sz['target_usd']:,.0f} risk is below Binance's minimum order for this coin, so skip or use the minimum."
    return (f"Position size: {sz['qty_txt']} {sz['coin']} (about ${sz['value']:,.0f} position value). "
            f"If the stop is hit you lose about ${sz['risk_usd']:,.0f} plus ~${sz['fees']:,.0f} fees; every +1R is about +${sz['usd_per_R']:,.0f}. "
            f"Use leverage only to cover the margin: the loss is set by the size and stop, not the leverage.")


def usd(R, pos):
    """R converted to dollars for an open/closed trade that has a size (trades opened before sizing existed have none)."""
    u = pos.get("usd_per_R")
    return f" (about {'+' if R >= 0 else '-'}${abs(R) * u:,.0f})" if u else ""


METRIC_ENDPOINTS = {"sum_open_interest": ("/futures/data/openInterestHist", "sumOpenInterest"),
                    "count_toptrader_long_short_ratio": ("/futures/data/topLongShortAccountRatio", "longShortRatio"),
                    "sum_toptrader_long_short_ratio": ("/futures/data/topLongShortPositionRatio", "longShortRatio"),
                    "count_long_short_ratio": ("/futures/data/globalLongShortAccountRatio", "longShortRatio"),
                    "sum_taker_long_short_vol_ratio": ("/futures/data/takerlongshortRatio", "buySellRatio")}


# ---------------- data for the breakout model ----------------
def kl_df(rows):
    df = pd.DataFrame(rows, columns=["t", "open", "high", "low", "close", "volume", "ct", "quote_volume", "count", "taker_buy_volume", "tbq", "i"])
    df.index = pd.to_datetime(df.t, unit="ms", utc=True)
    df = df[["open", "high", "low", "close", "volume", "quote_volume", "count", "taker_buy_volume"]].astype(float)
    return df[df.index + pd.Timedelta(hours=1) <= pd.Timestamp.now(tz="UTC")]          # closed bars only


def spot_klines(sym, bars=1000):
    for attempt in range(4):
        try:
            r = RA.S.get(SPOT + "/api/v3/klines", params={"symbol": sym, "interval": "1h", "limit": bars}, timeout=20); r.raise_for_status(); return r.json()
        except Exception as e:
            if attempt == 3: raise RuntimeError(f"Binance spot request failed: {e}")
            time.sleep(2 * (attempt + 1))


def metrics(sym, days=14):
    cols = {}
    for name, (path, field) in METRIC_ENDPOINTS.items():
        rows, end = [], None; start = pd.Timestamp.now(tz="UTC") - pd.Timedelta(days=days)
        for _ in range(12):
            p = {"symbol": sym, "period": "5m", "limit": 500}
            if end: p["endTime"] = end
            try: chunk = RA.get(path, p)
            except RuntimeError: break
            if not chunk: break
            rows = chunk + rows; end = int(chunk[0]["timestamp"]) - 1
            if pd.Timestamp(end, unit="ms", tz="UTC") < start or len(chunk) < 500: break
        s = pd.Series([float(r[field]) for r in rows], index=pd.to_datetime([int(r["timestamp"]) for r in rows], unit="ms", utc=True))
        cols[name] = s[~s.index.duplicated()].sort_index()
    return pd.DataFrame(cols)


def funding(sym, n=1200):
    rows, end = [], None
    while len(rows) < n:
        p = {"symbol": sym, "limit": 1000}
        if end: p["endTime"] = end
        chunk = RA.get("/fapi/v1/fundingRate", p)
        if not chunk: break
        rows = chunk + rows; end = int(chunk[0]["fundingTime"]) - 1
        if len(chunk) < 1000: break
    s = pd.Series([float(r["fundingRate"]) for r in rows], index=pd.to_datetime([int(r["fundingTime"]) for r in rows], unit="ms", utc=True).floor("min"))
    return s[~s.index.duplicated()].sort_index()


def bo_inputs(sym):
    fut = kl_df(RA.klines(sym, "/fapi/v1/klines", "1h", 2500))    # the model uses the last 1,500; the volatility filter needs ~92 days
    spot = kl_df(spot_klines(sym))
    pk = RA.klines(sym, "/fapi/v1/premiumIndexKlines", "1h", 1500)
    prem = pd.Series([float(r[4]) for r in pk], index=pd.to_datetime([r[0] for r in pk], unit="ms", utc=True))
    dk = RA.klines(sym, "/fapi/v1/klines", "1d", 300)
    daily = pd.Series([float(r[4]) for r in dk], index=pd.to_datetime([r[0] for r in dk], unit="ms", utc=True))
    return fut, spot, prem, metrics(sym), funding(sym), daily


# ---------------- Strategy 2 rules (the "recommended" set, switched on 10 Dec 2026; breakout_model.joblib itself is unchanged) ----------------
# Signal threshold = top 20% of each coin's out-of-sample model scores (80th percentile of the walk-forward scores of 7 Jun - 6 Dec 2026;
# chosen 11 Dec 2026 for about 7 trades a week. The top-20% values were BTC 0.2953, ETH 0.3006, SOL 0.2837, BNB 0.2943, XRP 0.2940,
# DOGE 0.2987, LINK 0.2860, AVAX 0.2942).
# The model file's own thresholds (bundle["thr"], the top ~7%) are kept as the fallback if the model is ever retrained.
# BNB, XRP, DOGE, LINK, AVAX (option C, 11 Dec 2026): same method, from the walk-forward scores of the downloaded 5m history.
BO_THR = {"BTCUSDT": 0.2834, "ETHUSDT": 0.2868, "SOLUSDT": 0.2756,
          "BNBUSDT": 0.2863, "XRPUSDT": 0.2832, "DOGEUSDT": 0.2884, "LINKUSDT": 0.2784, "AVAXUSDT": 0.2802}
S1_COINS = ("BTCUSDT", "ETHUSDT", "SOLUSDT")   # Strategy 1 and the range model: only these (backtest PF on the new coins was 1.0-1.45)
ALL_COINS = ["BTCUSDT", "ETHUSDT", "SOLUSDT", "BNBUSDT", "XRPUSDT", "DOGEUSDT", "LINKUSDT", "AVAXUSDT"]
BO_THR_FOR = "2026-12-06 16:00:00+00:00"     # the breakout model these thresholds belong to (bundle["trained_until"])
BO_TREND_MIN = -0.10                         # skip if the coin moved 10% or more AGAINST the trade over the last 30 days (720 1h closes)
BO_VOL_MAX = 1.2                             # skip if hourly ATR/price is 1.2x or more its median of the previous 90 days (2,160 1h bars)
BO_FNG_MIN_LONG, BO_FNG_MAX_SHORT = 35, 65   # yesterday's Fear & Greed print: no longs below 35, no shorts above 65
BO_VOL_GATE = BO_FNG_GATE = True             # both filters above block trades (option B had them off for part of 11 Dec 2026)
BO_CHECK_H, BO_CHECK_R = 24, 0.5             # at the 24th hourly close after entry, exit if the trade is below +0.5R (before fees)
BO_MAX_H = 72
# Value-area rule (added 10 Dec 2026): take a breakout only if the signal close is already outside YESTERDAY's value area (UTC day,
# 24 rows, 70%; vp_lib.day_va) in the breakout direction: a long above its VAH, a short below its VAL. No value area -> rule off.
# Backtest without it: 509 trades, PF 2.39 (2021-24 2.16, 2025-26 2.71), +442R. Breakouts it skips had PF about 1.8.
# Option C at top 20%: all 8 coins, all filters on. At top 20%: 1,339 trades, 4.7 a week, PF 1.97, +853R, -42R. BTC/ETH/SOL alone at
# top 20%: 451 trades, PF 2.59. Per coin PF at top 20%: BTC 1.93, ETH 3.09, SOL 2.46, BNB 1.59, XRP 1.65, DOGE 1.68, LINK 1.64,
# AVAX 1.56. The drawdown is in R at full 1% risk on every trade; with the split sizing the account's worst drawdown was -15.6%.
BO_STATS = {"period": "Jul 2021 - Nov 2026", "trades": 1671, "per_week": 5.9, "profit_factor": 1.89, "pf_2021_24": 1.69, "pf_2025_26": 2.19,
            "win_rate": 0.33, "avg_win_R": 3.82, "avg_loss_R": -0.98, "total_R": 981, "max_drawdown_R": -48}


def bo_thresholds(bundle):
    """The top-20% thresholds, but only with the model they were computed for; otherwise the model file's own (stricter) thresholds."""
    if str(bundle.get("trained_until")) == BO_THR_FOR: return dict(BO_THR)
    print(f"WARNING: breakout_model.joblib was trained to {bundle.get('trained_until')}, but the top-20% thresholds in desk.py (BO_THR) belong to "
          f"the model trained to {BO_THR_FOR}. Using the model file's own thresholds until BO_THR is recomputed.")
    thr = dict(bundle["thr"]); hi = max(thr.values())
    return {**{k: hi for k in BO_THR}, **thr}      # a coin the model file has no threshold for gets the strictest one


def bo_filters(fut):
    """Market state for the Strategy 2 filters at the last closed 1h bar (same formulas as the 10 Dec 2026 backtest).
    fut: closed 1h futures bars, at least ~2,400 of them so the 90-day volatility norm is complete."""
    c = fut.close; pc = c.shift()
    tr = pd.concat([fut.high - fut.low, (fut.high - pc).abs(), (fut.low - pc).abs()], axis=1).max(axis=1)
    ap = tr.ewm(alpha=1 / 14, adjust=False).mean() / c                          # the model's ATR (bo_lib.features) as % of price
    norm = ap.rolling(24 * 90, min_periods=240).median().shift(1)
    ret30 = float(c.iloc[-1] / c.iloc[-721] - 1) if len(c) > 720 else None
    vr = float(ap.iloc[-1] / norm.iloc[-1]) if len(c) > 240 and pd.notna(norm.iloc[-1]) else None
    return {"ret30d": ret30, "vol_ratio": vr}


def bo_blocks(side, flt, fng):
    """Every Strategy 2 filter that blocks this side, as {short label: reason}. Empty = allowed."""
    r, v = flt.get("ret30d"), flt.get("vol_ratio")
    if r is None or v is None: return {"no data": "there isn't enough 1h history to check the trend and volatility filters"}
    out = {}
    if r * side <= BO_TREND_MIN:
        out["trend"] = f"the coin is {r:+.1%} over the last 30 days, 10% or more against a {'long' if side > 0 else 'short'}"
    if BO_VOL_GATE and v >= BO_VOL_MAX:
        out["volatility"] = f"hourly volatility is {v:.2f}x its 90-day norm (limit {BO_VOL_MAX}x)"
    if BO_FNG_GATE and fng and side == 1 and fng["value"] < BO_FNG_MIN_LONG:
        out["F&G"] = f"Fear & Greed {fng['value']} ({fng['class']}) is below {BO_FNG_MIN_LONG}: no longs"
    if BO_FNG_GATE and fng and side == -1 and fng["value"] > BO_FNG_MAX_SHORT:
        out["F&G"] = f"Fear & Greed {fng['value']} ({fng['class']}) is above {BO_FNG_MAX_SHORT}: no shorts"
    y, p, sym = flt.get("y_va"), flt.get("price"), flt.get("sym")
    if y and p is not None and sym:                                 # value-area rule; no value area = rule off
        VAL, VAH = y[0], y[2]
        if side == 1 and not p > VAH:
            out["value area"] = (f"price {f(p, sym)} is not above yesterday's value area high {f(VAH, sym)} "
                                 f"(value area {f(VAL, sym)}-{f(VAH, sym)}): longs need a close above it")
        if side == -1 and not p < VAL:
            out["value area"] = (f"price {f(p, sym)} is not below yesterday's value area low {f(VAL, sym)} "
                                 f"(value area {f(VAL, sym)}-{f(VAH, sym)}): shorts need a close below it")
    return out


# ---------------- breakout signals and trade management ----------------
def f(x, sym): return RA.f(x, sym)


def manage(sym, pos, fut, al, out, st):
    """Walk closed 1h bars since the last update: stop check, trailing stop, 24h check, 72h time exit (same rules as the backtest)."""
    s = pos["side"]; bars = fut[fut.index > pd.Timestamp(pos["updated_to"])]
    D = fut.copy(); pc = D.close.shift()
    tr = pd.concat([D.high - D.low, (D.high - pc).abs(), (D.low - pc).abs()], axis=1).max(axis=1); atr = tr.ewm(alpha=1 / 14, adjust=False).mean()
    stop0 = pos["stop"]
    for t, b in bars.iterrows():
        pos["bars"] += 1; px = None; why = "stop / trailing stop hit"
        if s == 1:
            if b.open <= pos["stop"]: px = b.open
            elif b.low <= pos["stop"]: px = pos["stop"]
        else:
            if b.open >= pos["stop"]: px = b.open
            elif b.high >= pos["stop"]: px = pos["stop"]
        if px is None:
            pos["best"] = max(pos["best"], b.high) if s == 1 else min(pos["best"], b.low)
            ns = pos["best"] - s * 5.0 * float(atr.loc[t])
            if (s == 1 and ns > pos["stop"]) or (s == -1 and ns < pos["stop"]):
                pos["stop"] = float(ns); pos["stop_moves"] += 1
            gross = s * (b.close / pos["entry"] - 1) / pos["risk_pct"]
            if pos["bars"] >= BO_MAX_H: px = b.close; why = "time exit after 72h"
            elif pos.get("check_at") and pos["bars"] == BO_CHECK_H and gross < BO_CHECK_R:     # only trades opened under the 24h-check rules
                px = b.close; why = f"24h check failed: {gross:+.2f}R after 24h, needed +{BO_CHECK_R}R"
        pos["updated_to"] = str(t); pos["last"] = float(b.close)
        if px is not None:
            R = s * (px / pos["entry"] - 1) / pos["risk_pct"]
            pos.update(exit=float(px), exit_time=str(t + pd.Timedelta(hours=1)), R=float(R - 0.0014 / pos["risk_pct"]))
            al.send(f"{sym} STRATEGY 2 · BREAKOUT TRADE CLOSED ({why}): {'long' if s > 0 else 'short'} from {f(pos['entry'], sym)} exited ~{f(px, sym)} "
                    f"after {pos['bars']}h. Result about {pos['R']:+.2f}R after fees{usd(pos['R'], pos)}.")
            st.setdefault("closed", []).append({**pos, "sym": sym}); st["closed"] = st["closed"][-50:]
            return None
    pos["R_now"] = s * (pos["last"] / pos["entry"] - 1) / pos["risk_pct"]
    if pos["stop"] != stop0:                 # tell the user to move the exchange stop (once per hourly check)
        locked = s * (pos["stop"] / pos["entry"] - 1) / pos["risk_pct"]
        chk = (f" 24h check at {pd.Timestamp(pos['check_at']).tz_convert(SYD):%a %H:%M} Sydney: close then unless price is "
               f"{'at or above' if s > 0 else 'at or below'} {f(pos['check_px'], sym)} (+{BO_CHECK_R}R)."
               if pos.get("check_at") and pos["bars"] < BO_CHECK_H else "")
        al.send(f"{sym} STRATEGY 2 · MOVE STOP ({'long' if s > 0 else 'short'} from {f(pos['entry'], sym)}): "
                f"new stop {f(pos['stop'], sym)} (was {f(stop0, sym)}). It now locks in {locked:+.2f}R{usd(locked, pos)}. "
                f"Price {f(pos['last'], sym)}, open {pos['R_now']:+.2f}R{usd(pos['R_now'], pos)}, held {pos['bars']}h of 72h. No take-profit: the trailing stop is the exit.{chk}")
    return pos


def bo_step(sym, bundle, st, al, out, rng_state, inputs=None, thr_map=None):
    s = st.setdefault(sym, {"pos": None, "recent": [], "levels": {}, "scored_to": None})
    fut_all, spot, prem, met, fund, daily = inputs if inputs is not None else bo_inputs(sym)
    fut = fut_all.iloc[-1500:]                    # model + trade management see the same 1,500 bars as when they were validated
    last = fut.index[-1]
    if s["scored_to"] == str(last): return s
    if s["pos"]: s["pos"] = manage(sym, s["pos"], fut, al, out, st)
    D = BL.features(fut, spot, prem, met, fund, daily)
    E, lv = BL.events(D, fut, spot, met, only_last=True)
    s["levels"] = {k: [None if pd.isna(h) else float(h), None if pd.isna(l) else float(l)] for k, (h, l) in lv.items()}
    s["atr"] = float(D.atr.iloc[-1]); s["scored_to"] = str(last)
    thr = (thr_map or bo_thresholds(bundle))[sym]
    flt = bo_filters(fut_all); fng = MR.fear_greed()
    va = va_rules(sym, last)                       # yesterday's value area for the value-area rule (None = rule off)
    flt.update(sym=sym, price=float(fut.close.iloc[-1]), y_va=None if va["y"] is None else [float(x) for x in va["y"]])
    s["filters"] = {**flt, "fng": fng["value"] if fng else None, "fng_class": fng["class"] if fng else None,
                    "long": bo_blocks(1, flt, fng), "short": bo_blocks(-1, flt, fng), "at": str(last + pd.Timedelta(hours=1))}
    if not E.empty:
        E["score"] = BL.score(E, bundle)
        for _, e in E.iterrows():
            side = int(e.side); ok = bool(e.score >= thr)
            why = bo_blocks(side, flt, fng) if ok else {}
            take = ok and not why and s["pos"] is None
            rec = {"t": str(last + pd.Timedelta(hours=1)), "side": side, "setup": e.setup, "what": BL.describe(e.setup, side),
                   "score": round(float(e.score), 3), "thr": round(thr, 3), "taken": bool(take), "price": float(D.close.iloc[-1])}
            if ok and not take:
                rec["why_not"] = "; ".join(why.values()) if why else "a trade on this coin is already open"
                rec["skip"] = " + ".join(why) if why else "trade open"
            s["recent"] = ([rec] + s["recent"])[:30]
            if ok:                                    # log every qualifying breakout, taken or not, to keep score of the filters
                new_file = not (out / "bo_setups_log.csv").exists()
                with open(out / "bo_setups_log.csv", "a", encoding="utf-8") as fh:
                    if new_file: fh.write("time,symbol,side,price,score,thr,setup,taken,why_not,ret30d,vol_ratio,fear_greed\n")
                    fh.write(f"{rec['t']},{sym},{'long' if side > 0 else 'short'},{rec['price']},{e.score:.4f},{thr:.4f},{e.setup},{take},"
                             f"\"{rec.get('why_not', '')}\",{'' if flt['ret30d'] is None else round(flt['ret30d'], 4)},"
                             f"{'' if flt['vol_ratio'] is None else round(flt['vol_ratio'], 3)},{'' if not fng else fng['value']}\n")
            if ok and why and s["pos"] is None:      # tell the user once, so a skipped breakout isn't a mystery
                al.send(f"{sym} STRATEGY 2 · SKIPPED BREAKOUT {'LONG' if side > 0 else 'SHORT'} (no trade, nothing to do): {rec['what']} and the ML score "
                        f"{e.score:.2f} cleared the threshold {thr:.2f}, but {rec['why_not']}. In the backtest, breakouts skipped by these filters "
                        f"did worse than the ones kept.")
            if not take: continue
            entry = float(D.close.iloc[-1]); atr = float(D.atr.iloc[-1]); stop = entry - side * 1.5 * atr
            same = sum(1 for k, v in st.items() if isinstance(v, dict) and v.get("pos") and v["pos"]["side"] == side)
            size = f"full size (${USD_PER_R:,.0f} per 1R)" if same == 0 else f"split size: {100 // (1 + same)}% of normal risk ({same} other {'long' if side > 0 else 'short'} open)"
            sz = sizing(sym, entry, stop, USD_PER_R / (1 + same))
            t_in = last + pd.Timedelta(hours=1)
            check_at = t_in + pd.Timedelta(hours=BO_CHECK_H); exit_by = t_in + pd.Timedelta(hours=BO_MAX_H)
            check_px = entry + side * BO_CHECK_R * 1.5 * atr                       # +0.5R in price
            s["pos"] = {"side": side, "entry": entry, "stop": float(stop), "best": entry, "risk_pct": 1.5 * atr / entry, "bars": 0, "stop_moves": 0,
                        "opened": rec["t"], "updated_to": str(last), "setup": e.setup, "score": rec["score"], "last": entry, "R_now": 0.0,
                        "check_at": str(check_at), "check_px": float(check_px), "exit_by": str(exit_by),
                        "qty": sz["qty"], "usd_per_R": sz["usd_per_R"], "value_usd": sz["value"]}
            warn = ""
            rs_ = rng_state.get(sym, {}); r = rs_.get("active"); lb = rs_.get("last_break")
            broke_active = r and pd.Timestamp(r["defined"]) <= last and (entry > r["U"] or entry < r["L"])
            if broke_active or (lb and pd.Timestamp(lb) >= last - pd.Timedelta(hours=1)): warn = "\n" + STRONG_RANGE_WARNING
            age = (pd.Timestamp.now(tz="UTC") - t_in).total_seconds() / 60
            if age > 10: warn += f"\nNote: this signal is from the {t_in.tz_convert(SYD):%H:%M} Sydney close, {age:.0f} min ago. Check price hasn't run away from the entry."
            y = flt.get("y_va")
            passed = (f"30-day move {flt['ret30d']:+.1%}, volatility {flt['vol_ratio']:.2f}x its 90-day norm"
                      + ("" if BO_VOL_GATE else " (information only)") + ", "
                      + (f"Fear & Greed (yesterday{'' if BO_FNG_GATE else ', information only'}) {fng['value']} ({fng['class']})" if fng else "Fear & Greed unavailable")
                      + (f", price {'above' if side > 0 else 'below'} yesterday's value area ({f(y[0], sym)}-{f(y[2], sym)})" if y
                         else ", yesterday's value area unavailable (value-area rule off)"))
            txt = (f"{sym} STRATEGY 2 · TAKE BREAKOUT {'LONG' if side > 0 else 'SHORT'} now (ML score {e.score:.2f}, threshold {thr:.2f})\n"
                   f"Signal: {rec['what']}.\n"
                   f"Entry: market, about {f(entry, sym)}\n"
                   f"Stop: {f(stop, sym)} ({1.5 * atr / entry:.2%} away, 1.5x ATR)\n"
                   f"Then: trailing stop 5x ATR (I'll update it every hour). No fixed target.\n"
                   f"24h check at {check_at.tz_convert(SYD):%a %d %b %H:%M} Sydney: if that hourly close is not {'at or above' if side > 0 else 'at or below'} "
                   f"{f(check_px, sym)} (+{BO_CHECK_R}R), close at market (I'll alert you). Otherwise exit at the trailing stop, or at market at "
                   f"{exit_by.tz_convert(SYD):%a %d %b %H:%M} Sydney (72h).\n"
                   f"Filters passed: {passed}.\n"
                   f"Size: {size}.\n"
                   f"{size_lines(sz)}{warn}")
            png = out / f"{sym}_signal_{last:%Y%m%d_%H%M}.png"
            try: RA.chart(fut.iloc[-60:], None, sym, png, (last, entry, f"TAKE {'LONG' if side > 0 else 'SHORT'}", "#16a37a" if side > 0 else "#ff6f59"), tf="1h", stop=stop)
            except Exception: png = None
            al.send(txt, png)
            new_file = not (out / "signals.csv").exists()
            with open(out / "signals.csv", "a", encoding="utf-8") as fh:
                if new_file: fh.write("time,symbol,side,entry,stop,score,thr,setup,ret30d,vol_ratio,fear_greed\n")
                fh.write(f"{rec['t']},{sym},{'long' if side > 0 else 'short'},{entry},{stop},{e.score:.3f},{thr:.3f},{e.setup},"
                         f"{flt['ret30d']:.4f},{flt['vol_ratio']:.3f},{'' if not fng else fng['value']}\n")
    return s


# ---------------- strategy 1: mean reversion (W / M at previous-day / previous-week levels) ----------------
LVL_NAME = {1: {"PDL": "previous-day low", "PWL": "previous-week low"}, -1: {"PDL": "previous-day high", "PWL": "previous-week high"}}


def lvl_text(tag, side):
    return " and ".join(LVL_NAME[side][x] for x in tag.split("+"))


def mr_step(sym, mr, st, al, out, bst):
    """Every 15m close: manage the open Strategy 1 trade, list W/M patterns still forming, and signal a confirmed one."""
    s = st.setdefault(sym, {})
    for k, v in (("pos", None), ("recent", []), ("pending", []), ("levels", {}), ("scored_to", None)): s.setdefault(k, v)
    df = MR.live_bars(RA, sym)
    last = df.index[-1]
    if s["scored_to"] == str(last): return s
    if s["pos"]:
        pos, done = MR.manage(s["pos"], df); s["pos"] = pos
        if done:
            sd = done["side"]
            al.send(f"{sym} STRATEGY 1 · MEAN-REVERSION TRADE CLOSED ({done['why']}): {'long' if sd > 0 else 'short'} from {f(done['entry'], sym)} "
                    f"exited ~{f(done['exit'], sym)} after {done['bars'] / 4:.0f}h. Result about {done['R']:+.2f}R after fees{usd(done['R'], done)}.")
            st.setdefault("closed", []).append({**done, "sym": sym}); st["closed"] = st["closed"][-50:]
    PDL, PDH, PWL, PWH = MR.levels(df)
    s["levels"] = {"pday": [float(PDH[-1]), float(PDL[-1])], "pweek": [float(PWH[-1]), float(PWL[-1])]}
    fng = MR.fear_greed(); s["fng"] = fng
    try:                                    # positioning: a rule (skip crowded trades), and logged locally (Binance keeps only 30 days)
        posn = MR.positioning(RA, sym); s["positioning"] = posn
        new_file = not (out / "positioning_log.csv").exists()
        with open(out / "positioning_log.csv", "a", encoding="utf-8") as fh:
            if new_file: fh.write("time,symbol,top_account_ratio,top_account_z30,global_account_ratio,top_position_ratio,fear_greed_yesterday\n")
            fh.write(f"{posn['t']},{sym},{posn['top_acc']},{'' if posn['z30'] is None else round(posn['z30'], 3)},{posn['global_acc']},{posn['top_pos']},"
                     f"{'' if not fng else fng['value']}\n")
    except Exception as e:
        posn = None; s["positioning"] = {"error": str(e)[:200]}
    fm = lambda v: f(v, sym)
    w_now = va_rules(sym, last)["w"]                 # the 7-day value area for the value-area rule (None = rule off)
    s["week_va"] = None if w_now is None else {"val": float(w_now[0]), "poc": float(w_now[1]), "vah": float(w_now[2]),
                                               "from": str((last.floor("D") - pd.Timedelta(days=7)).date()), "to": str((last.floor("D") - pd.Timedelta(days=1)).date())}
    ev, pend = MR.detect(df, sym[:3], first=len(df) - 200, live=True)
    seen = set(); s["pending"] = []
    for p in pend:
        if (p["side"], p["t_p2"]) in seen: continue
        seen.add((p["side"], p["t_p2"]))
        s["pending"].append({**p, "where": lvl_text(p["lvl"], p["side"]),
                             "blocked": "; ".join(MR.blocks(p["side"], fng, posn, p.get("D_atr"), price=p["neck"], wva=w_now, fmt=fm).values()) or None})
    since = pd.Timestamp(s["scored_to"]) if s["scored_to"] else last - pd.Timedelta(minutes=15)
    for x in ev:
        if x["kind"] != "confirmed" or not x["at_level"] or not (since < x["t"] <= last): continue
        if any(r["t"] == str(x["t"] + pd.Timedelta(minutes=15)) and r["side"] == x["side"] for r in s["recent"]): continue
        side = x["side"]
        score = float(mr["booster"].predict(pd.DataFrame([x])[MR.FEATS].astype(float))[0]); thr = mr["thr"]
        fresh = x["t"] >= last - pd.Timedelta(minutes=15)                     # don't act on a signal more than one bar old
        wv = va_rules(sym, x["t"])["w"]
        why = MR.blocks(side, fng, posn, x["D_atr"], price=float(x["entry"]), wva=wv, fmt=fm); blocked = "; ".join(why.values())
        take = score >= thr and s["pos"] is None and fresh and not blocked
        rec = {"t": str(x["t"] + pd.Timedelta(minutes=15)), "side": side, "where": lvl_text(x["lvl"], side), "score": round(score, 3),
               "thr": round(thr, 3), "taken": bool(take), "entry": float(x["entry"]), "stop": float(x["stop"]), "neck": float(x["neck"]),
               "fng": fng["value"] if fng else None, "pos_z": (posn or {}).get("z30"), "depth": round(float(x["D_atr"]), 2)}
        if score >= thr and not take:
            rec["why_not"] = (blocked if blocked else "a Strategy 1 trade on this coin is already open" if s["pos"] else "signal is stale (desk was off)")
            rec["skip"] = " + ".join(why) if why else ("trade open" if s["pos"] else "stale")
        s["recent"] = ([rec] + s["recent"])[:30]
        if score >= thr and blocked and fresh and s["pos"] is None:      # tell the user once, so a skipped setup isn't a mystery
            al.send(f"{sym} STRATEGY 1 · SKIPPED {'LONG' if side > 0 else 'SHORT'} (no trade, nothing to do): the {'W' if side > 0 else 'M'} at the {rec['where']} "
                    f"scored {score:.2f} (threshold {thr:.2f}), but {blocked}. In the backtest, setups skipped for these reasons lost money overall.")
        if score >= thr:                                                    # log every qualifying setup, taken or not, to keep score
            new_file = not (out / "mr_setups_log.csv").exists()
            with open(out / "mr_setups_log.csv", "a", encoding="utf-8") as fh:
                if new_file: fh.write("time,symbol,side,entry,stop,score,thr,level,taken,why_not,fear_greed,top_acc_z30,depth_atr\n")
                fh.write(f"{rec['t']},{sym},{'long' if side > 0 else 'short'},{rec['entry']},{rec['stop']},{score:.4f},{thr:.4f},{x['lvl']},{take},"
                         f"\"{rec.get('why_not', '')}\",{rec['fng'] if rec['fng'] is not None else ''},{'' if rec['pos_z'] is None else round(rec['pos_z'], 3)},{rec['depth']}\n")
        if not take: continue
        entry, stop = float(x["entry"]), float(x["stop"]); risk = abs(entry - stop) / entry
        t_in = x["t"] + pd.Timedelta(minutes=15)
        exit_by = t_in + pd.Timedelta(hours=72); check_at = t_in + pd.Timedelta(hours=12)
        sz = sizing(sym, entry, stop, USD_PER_R * S1_SIZE)
        s["pos"] = {"side": side, "entry": entry, "stop": stop, "risk_pct": risk, "bars": 0, "opened": rec["t"], "exit_by": str(exit_by),
                    "check_at": str(check_at), "updated_to": str(last), "where": rec["where"], "neck": rec["neck"], "score": rec["score"],
                    "last": entry, "R_now": 0.0, "fng": rec["fng"], "pos_z": rec["pos_z"], "depth": rec["depth"],
                    "qty": sz["qty"], "usd_per_R": sz["usd_per_R"], "value_usd": sz["value"]}
        lv = {("PDL", 1): PDL, ("PWL", 1): PWL, ("PDL", -1): PDH, ("PWL", -1): PWH}
        lv_txt = ", ".join(f"{LVL_NAME[side][k]} {f(float(lv[(k, side)][x['e']]), sym)}" for k in x["lvl"].split("+"))
        other = (bst.get(sym) or {}).get("pos")
        warn = ""
        if other:
            warn = (f"\nNote: a Strategy 2 breakout {'long' if other['side'] > 0 else 'short'} is also open on {sym}"
                    + (" in the OPPOSITE direction. They are separate trades; check your exchange doesn't net them into one position." if other["side"] != side else "."))
        txt = (f"{sym} STRATEGY 1 · TAKE MEAN-REVERSION {'LONG' if side > 0 else 'SHORT'} now (ML score {score:.2f}, threshold {thr:.2f})\n"
               f"Setup: {'W (double bottom)' if side > 0 else 'M (double top)'} at the {lv_txt}. "
               f"{'Lows' if side > 0 else 'Highs'} {f(x['low'], sym)}, neckline {f(x['neck'], sym)}: the 15m candle just closed {'above' if side > 0 else 'below'} it.\n"
               f"Entry: market, about {f(entry, sym)}\n"
               f"Stop: {f(stop, sym)} ({risk:.2%} away). Fixed: don't move it.\n"
               f"Target: none.\n"
               f"12h check at {check_at.tz_convert(SYD):%a %d %b %H:%M} Sydney: if price is then still {'below' if side > 0 else 'above'} the entry, close at market "
               f"(I'll alert you). Otherwise hold; if the stop isn't hit, close at market at {exit_by.tz_convert(SYD):%a %d %b %H:%M} Sydney (72h).\n"
               f"Filters passed: "
               + (f"Fear & Greed (yesterday) {fng['value']} ({fng['class']})" if fng else "Fear & Greed unavailable (gate off)")
               + (f"; top-trader positioning z {rec['pos_z']:+.1f} vs 30 days (skip at {'+' if side > 0 else '-'}{MR.POS_MAX_Z} or beyond)"
                  if rec["pos_z"] is not None else "; positioning unavailable (rule off)")
               + f"; {'W' if side > 0 else 'M'} depth {rec['depth']:.1f} ATR (needs more than {MR.MIN_DEPTH_ATR})"
               + (f"; price {'not above the 7-day value area high' if side > 0 else 'not below the 7-day value area low'} {f(wv[2] if side > 0 else wv[0], sym)}"
                  if wv else "; 7-day value area unavailable (value-area rule off)") + ".\n"
               + f"Size: {MR.RISK}: a quarter of a full Strategy 2 trade.\n{size_lines(sz)}\n{mr.get('bt', '')}{warn}")
        png = out / f"{sym}_mr_{last:%Y%m%d_%H%M}.png"
        try: RA.chart(df.iloc[-300:], None, sym, png, (x["t"], entry, f"S1 {'LONG' if side > 0 else 'SHORT'}", "#16a37a" if side > 0 else "#ff6f59"), stop=stop)
        except Exception: png = None
        al.send(txt, png)
        new_file = not (out / "mr_signals.csv").exists()
        with open(out / "mr_signals.csv", "a", encoding="utf-8") as fh:
            if new_file: fh.write("time,symbol,side,entry,stop,score,thr,level,fear_greed,top_acc_z30,depth_atr\n")
            fh.write(f"{rec['t']},{sym},{'long' if side > 0 else 'short'},{entry},{stop},{score:.4f},{thr:.4f},{x['lvl']},"
                     f"{rec['fng'] if rec['fng'] is not None else ''},{'' if rec['pos_z'] is None else round(rec['pos_z'], 3)},{rec['depth']}\n")
    s["scored_to"] = str(last)
    return s


# ---------------- dashboard ----------------
def write_dashboard(out, coins, rst, bst, recent15, feed, mst=None, mr_info=None, bo_info=None):
    data = {"updated": datetime.now(timezone.utc).isoformat(), "coins": {}}
    for sym in coins:
        df = recent15.get(sym)
        # [time, open, high, low, close, volume, taker buy volume]  (the last two feed the order-flow display only)
        candles = [] if df is None else [[int(t.value // 10**9), round(r.open, 4), round(r.high, 4), round(r.low, 4), round(r.close, 4),
                                          round(r.volume, 3), round(r.taker_buy_volume, 3)] for t, r in df.iloc[-288:].iterrows()]
        b = bst.get(sym, {}); r = rst.get(sym, {}); m = (mst or {}).get(sym, {})
        data["coins"][sym] = {"candles": candles, "range": r.get("active"), "range_scores": r.get("last_scores"),
                              "pos": b.get("pos"), "recent": b.get("recent", [])[:12], "levels": b.get("levels", {}), "atr": b.get("atr"),
                              "bo_filters": b.get("filters"),
                              "mr": {"pos": m.get("pos"), "recent": m.get("recent", [])[:10], "pending": m.get("pending", [])[:6],
                                     "levels": m.get("levels", {}), "error": m.get("error"), "fng": m.get("fng"),
                                     "positioning": m.get("positioning"), "week_va": m.get("week_va")}}
    data["closed"] = bst.get("closed", [])[-20:]
    data["mr_closed"] = (mst or {}).get("closed", [])[-20:]
    data["mr_info"] = mr_info or {}
    data["bo_info"] = bo_info or {}
    data["feed"] = feed[-40:]
    tmp = out / "data.json.tmp"; tmp.write_text(json.dumps(data, default=str))
    # Windows refuses the swap while another program (e.g. the dashboard fetching data.json) has the file open: retry briefly
    for i in range(20):
        try:
            tmp.replace(out / "data.json"); return
        except PermissionError:
            time.sleep(0.25)
    print("dashboard: data.json was busy, skipped this update (the next one comes in 15 minutes)")


TF_MIN = {"5m": 5, "15m": 15}


def chart_klines(sym, tf, cache={}, lock=threading.Lock()):
    """Closed futures candles for the dashboard chart only (not used by the models). Cached for 20s."""
    key = (sym, tf)
    with lock:
        hit = cache.get(key)
        if hit and time.time() - hit[0] < 20: return hit[1]
    rows = RA.klines(sym, "/fapi/v1/klines", tf, 576)
    now_ms = time.time() * 1000
    out = [[int(r[0]) // 1000, float(r[1]), float(r[2]), float(r[3]), float(r[4]), float(r[5]), float(r[9])]
           for r in rows if int(r[0]) + TF_MIN[tf] * 60000 <= now_ms]
    with lock: cache[key] = (time.time(), out)
    return out


VP_DAYS = 9                       # whole UTC days of 1-minute bars kept: the dashboard shows the last 8; the value-area rules need the
                                  # 7 full days before a signal's day, which can be 8 days back for a 23:45 bar checked after midnight


def vp_bars(sym, cache={}, lock=threading.Lock()):
    """Closed 1-minute futures bars [time, high, low, close, volume, taker-buy volume] for the dashboard's volume profile and the
    two value-area rules: today's UTC day and the previous VP_DAYS - 1. Topped up at most every 20s."""
    with lock:
        hit = cache.get(sym)
        if hit and time.time() - hit[0] < 20: return hit[1]
    now_ms = int(time.time() * 1000)
    start_ms = (now_ms // 86_400_000 - (VP_DAYS - 1)) * 86_400_000
    old = [b for b in (hit[1] if hit else []) if b[0] * 1000 >= start_ms]
    if old and now_ms - old[-1][0] * 1000 < 1400 * 60_000:          # one request tops up to 1,500 minutes
        rows = RA.get("/fapi/v1/klines", {"symbol": sym, "interval": "1m", "startTime": old[-1][0] * 1000 + 60_000, "limit": 1500})
    else:
        old, rows = [], RA.klines(sym, "/fapi/v1/klines", "1m", (now_ms - start_ms) // 60_000 + 1)
    new = [[int(r[0]) // 1000, float(r[2]), float(r[3]), float(r[4]), float(r[5]), float(r[9])] for r in rows
           if int(r[0]) >= start_ms and int(r[0]) + 60_000 <= now_ms and (not old or int(r[0]) // 1000 > old[-1][0])]
    bars = old + new
    with lock: cache[sym] = (time.time(), bars)
    return bars


def va_rules(sym, t, cache={}, lock=threading.Lock()):
    """Value areas the two value-area rules use for a signal on the bar that opened at t (UTC), from the same 1-minute bars as the
    dashboard (vp_lib.py): "y" = yesterday's (the UTC day before t's day, 24 rows; Strategy 2), "w" = the 7 full UTC days before
    t's day (Strategy 1). Each is (VAL, POC, VAH), or None if it can't be computed: then that rule is off and the alert says so."""
    d = int(pd.Timestamp(t).timestamp() // VP.DAY_S)
    with lock:
        if (sym, d) in cache: return cache[(sym, d)]
    out = {"day": d, "y": None, "w": None}
    try:
        b = np.asarray(vp_bars(sym), float)
        if len(b):
            tt, h, l, v = b[:, 0], b[:, 1], b[:, 2], b[:, 4]
            out["y"] = VP.day_va(tt, h, l, v, d - 1); out["w"] = VP.week_va(tt, h, l, v, d - 1)
    except Exception as e:
        out["error"] = str(e)[:200]; print(f"{sym}: value areas unavailable ({out['error']}); the value-area rules are off for now")
    if out["y"] is not None and out["w"] is not None:
        with lock: cache[(sym, d)] = out                          # complete days never change, so keep the answer
    return out


def serve(folder, port, coins=()):
    from urllib.parse import urlparse, parse_qs

    class Quiet(SimpleHTTPRequestHandler):
        def log_message(self, *a, **k): pass          # keep the terminal for alerts, not page requests

        def end_headers(self):                        # never let the browser show a stale page or stale data
            self.send_header("Cache-Control", "no-store"); super().end_headers()

        def do_GET(self):
            u = urlparse(self.path)
            if u.path not in ("/klines", "/vp"): return super().do_GET()
            q = parse_qs(u.query); sym = q.get("sym", [""])[0]; tf = q.get("tf", [""])[0]
            if sym not in coins or (u.path == "/klines" and tf not in TF_MIN):
                self.send_error(400, "unknown coin or timeframe"); return
            try: since = int(q.get("since", ["0"])[0] or 0)
            except ValueError: self.send_error(400, "since must be a unix time in seconds"); return
            try:
                rows = [b for b in vp_bars(sym) if b[0] > since] if u.path == "/vp" else chart_klines(sym, tf)
                body = json.dumps(rows).encode(); code = 200
            except Exception as e:
                body = json.dumps({"error": str(e)}).encode(); code = 502
            self.send_response(code); self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body))); self.end_headers()
            self.wfile.write(body)
    handler = functools.partial(Quiet, directory=str(folder))
    ThreadingHTTPServer(("127.0.0.1", port), handler).serve_forever()


class Feed(RA.Alerter):
    def __init__(self, a, out):
        super().__init__(a, out); self.items = []

    def send(self, text, png=None):
        super().send(text, png)
        self.items.append({"t": datetime.now(timezone.utc).isoformat(), "text": text}); self.items = self.items[-200:]


def main():
    global USD_PER_R
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--coins", nargs="+", default=ALL_COINS)
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--usd-per-r", type=float, default=USD_PER_R, help="dollars at risk on a full-size Strategy 2 trade (default 1000)")
    ap.add_argument("--zone-alerts", action="store_true")
    ap.add_argument("--tg-token", default=os.getenv("TELEGRAM_TOKEN")); ap.add_argument("--tg-chat", default=os.getenv("TELEGRAM_CHAT_ID"))
    ap.add_argument("--out", default=str(Path.home() / "trading_desk"))
    ap.add_argument("--test-telegram", action="store_true", help="send one test message to Telegram and stop")
    a = ap.parse_args()
    USD_PER_R = a.usd_per_r
    if a.test_telegram:
        if not (a.tg_token and a.tg_chat):
            print("Telegram is not set up: TELEGRAM_TOKEN and/or TELEGRAM_CHAT_ID are missing in this terminal."); return
        r = requests.post(f"https://api.telegram.org/bot{a.tg_token}/sendMessage",
                          data={"chat_id": a.tg_chat, "text": "Trading desk test: Telegram alerts are working. Entry, stop, stop moves and exits will arrive here."}, timeout=20)
        print("Telegram test sent OK - check your phone." if r.ok else f"Telegram test FAILED: {r.status_code} {r.text[:300]}"); return
    print("Telegram alerts: ON" if (a.tg_token and a.tg_chat) else "Telegram alerts: OFF (set TELEGRAM_TOKEN and TELEGRAM_CHAT_ID to turn on)")
    import lightgbm as lgb, joblib
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    (out / "index.html").write_text((HERE / "dashboard.html").read_text(encoding="utf-8"), encoding="utf-8")
    load_lots(a.coins)
    print(f"Position sizing: ${USD_PER_R:,.0f} per 1R on a full-size Strategy 2 trade, ${USD_PER_R * S1_SIZE:,.0f} on Strategy 1")
    print("Loading models...")
    rmodels = {s: {"booster": lgb.Booster(model_file=str(HERE / f"range_model_{s[:3].lower()}.txt")), **json.load(open(HERE / f"range_model_{s[:3].lower()}.json"))} for s in a.coins if s in S1_COINS}
    bundle = joblib.load(HERE / "breakout_model.joblib")                 # read only: the model file is never changed
    bo_thr = bo_thresholds(bundle); top15 = bo_thr == BO_THR
    print("Strategy 2 thresholds (" + ("top 20% of scores" if top15 else "model file's own, top ~7%") + "): "
          + ", ".join(f"{k[:3]} {v:.3f}" for k, v in bo_thr.items()))
    bo_info = {"thr": bo_thr, "top15": top15, "stats": BO_STATS, "trend_min": BO_TREND_MIN, "vol_max": BO_VOL_MAX,
               "vol_gate": BO_VOL_GATE, "fng_gate": BO_FNG_GATE,
               "fng_min_long": BO_FNG_MIN_LONG, "fng_max_short": BO_FNG_MAX_SHORT, "check_h": BO_CHECK_H, "check_r": BO_CHECK_R, "max_h": BO_MAX_H,
               "va_rule": True, "s1_coins": list(S1_COINS)}
    mr = None
    try:
        mj = json.load(open(HERE / "mr_model.json"))
        bt = mj.get("rules_backtest") or mj.get("walk_forward")          # rules_backtest = the live rules (backtest_rules.py)
        mr = {"booster": lgb.Booster(model_file=str(HERE / "mr_model.txt")), "thr": mj["thr"], "bt": MR.backtest_text(bt)}
        mr_info = {"thr": mj["thr"], "trained_to": mj["trained_to"], "stats": bt, "risk": MR.RISK, "fng_min_long": MR.FNG_MIN_LONG,
                   "fng_max_short": MR.FNG_MAX_SHORT, "fng_gate": MR.FNG_GATE, "pos_max_z": MR.POS_MAX_Z, "min_depth": MR.MIN_DEPTH_ATR, "va_rule": True}
    except Exception as e:
        mr_info = {"error": f"Strategy 1 model not loaded ({e}). Run: py train_mr.py"}
        print(mr_info["error"])
    sf = out / "desk_state.json"
    st = json.load(open(sf)) if sf.exists() else {"ranges": {}, "breakouts": {}}
    st.setdefault("meanrev", {})
    al = Feed(a, out)
    threading.Thread(target=serve, args=(out, a.port, tuple(a.coins)), daemon=True).start()
    print(f"Dashboard: http://localhost:{a.port}   (VS Code: Ctrl+Shift+P -> Simple Browser: Show)")
    recent15 = {}; first = True
    while True:
        for sym in a.coins:
            try:
                df = RA.fetch_recent(sym, 300); recent15[sym] = df
                rs = st["ranges"]
                if sym in rmodels:                                          # the range model exists for BTC / ETH / SOL only
                    if first and not (rs.get(sym) or {}).get("active"): rs.setdefault(sym, {})["scored_at"] = None
                    RA.step(sym, rmodels[sym], rs, al, out, a.zone_alerts, recent=df)
                if sym in rmodels and first and rs[sym].get("scored_at") is None:          # started mid-hour: score the last completed hour now
                    h = df[(df.index + pd.Timedelta(minutes=15)).minute == 0]
                    RA.step(sym, rmodels[sym], rs, al, out, a.zone_alerts, recent=h)
                hour_closed = (df.index[-1] + pd.Timedelta(minutes=15)).minute == 0
                if hour_closed or first:
                    bo_step(sym, bundle, st["breakouts"], al, out, rs, thr_map=bo_thr)
            except Exception as e:
                print(f"{sym}: error {e}")
            if mr and sym in S1_COINS:
                try:
                    mr_step(sym, mr, st["meanrev"], al, out, st["breakouts"]); st["meanrev"][sym].pop("error", None)
                except Exception as e:
                    print(f"{sym}: strategy 1 error {e}"); st["meanrev"].setdefault(sym, {})["error"] = str(e)
        st["ranges"] = {k: v for k, v in st["ranges"].items()}
        json.dump(st, open(sf, "w"), default=str, indent=1)
        try:   # a dashboard file problem must never stop the alerts
            write_dashboard(out, a.coins, st["ranges"], st["breakouts"], recent15, al.items, st["meanrev"], mr_info, bo_info)
        except Exception as e:
            print(f"dashboard: could not write data.json ({e}); alerts keep running")
        first = False
        now = datetime.now(timezone.utc)
        nxt = now.replace(minute=now.minute - now.minute % 15, second=40, microsecond=0)
        while nxt <= now: nxt += timedelta(minutes=15)
        time.sleep(max(20, (nxt - now).total_seconds()))


if __name__ == "__main__":
    main()
