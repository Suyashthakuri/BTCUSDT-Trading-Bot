"""
TRADING DESK - live ranges + breakout signals for BTCUSDT, ETHUSDT, SOLUSDT, with a dashboard you open inside VS Code.

What it does (runs every 15 minutes, models run at each hour close). Three things:
  1 RANGES   the range model defines the active range (narrowest 0.6-5% wide with >= 80% hold probability) and alerts
             when a 15m candle closes beyond it (breakout of the range).
  2 STRATEGY 1 - MEAN REVERSION (mr_lib.py, mr_model.txt): at each 15m close, a W at the previous-day / previous-week low
             (or an M at the high) whose neckline just broke, scored by its own ML model. Fixed stop beyond the lows,
             no target, out at 12h if still below entry, else exit after 72h. No longs when yesterday's Fear & Greed < 25,
             no shorts when > 75. Top-trader positioning is shown as a paper flag only. Paper-trade first, 0.25% risk.
  3 STRATEGY 2 - BREAKOUTS   the ML breakout strategy: at each 1h close it checks for a fresh break of the 24h / 3-day / 7-day,
             previous-day, previous-week or Asia high/low, scores it, and when the score clears the coin's threshold
             tells you to TAKE THE TRADE: side, entry, stop (1.5 x ATR), trailing stop (5 x ATR, updated hourly),
             max hold 72h. It then follows the trade and tells you when it's closed and the result in R.
  DASHBOARD  http://localhost:8765  - open it in VS Code: Ctrl+Shift+P -> "Simple Browser: Show" -> paste the address.

Run:   python desk.py                       (all three coins)
       python desk.py --coins BTCUSDT ETHUSDT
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

SPOT = "https://api.binance.com"
SYD = "Australia/Sydney"
STRONG_RANGE_WARNING = ("Caution: this breaks a range the range model rated strong. In 2022-26 such breakouts mostly failed "
                        "(11 trades, profit factor 0.4). Consider skipping or half size.")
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
    fut = kl_df(RA.klines(sym, "/fapi/v1/klines", "1h", 1500))
    spot = kl_df(spot_klines(sym))
    pk = RA.klines(sym, "/fapi/v1/premiumIndexKlines", "1h", 1500)
    prem = pd.Series([float(r[4]) for r in pk], index=pd.to_datetime([r[0] for r in pk], unit="ms", utc=True))
    dk = RA.klines(sym, "/fapi/v1/klines", "1d", 300)
    daily = pd.Series([float(r[4]) for r in dk], index=pd.to_datetime([r[0] for r in dk], unit="ms", utc=True))
    return fut, spot, prem, metrics(sym), funding(sym), daily


# ---------------- breakout signals and trade management ----------------
def f(x, sym): return RA.f(x, sym)


def manage(sym, pos, fut, al, out, st):
    """Walk closed 1h bars since the last update: stop check, trailing stop, 72h time exit (same rules as the backtest)."""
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
            if pos["bars"] >= 72: px = b.close; why = "time exit after 72h"
        pos["updated_to"] = str(t); pos["last"] = float(b.close)
        if px is not None:
            R = s * (px / pos["entry"] - 1) / pos["risk_pct"]
            pos.update(exit=float(px), exit_time=str(t + pd.Timedelta(hours=1)), R=float(R - 0.0014 / pos["risk_pct"]))
            al.send(f"{sym} STRATEGY 2 · BREAKOUT TRADE CLOSED ({why}): {'long' if s > 0 else 'short'} from {f(pos['entry'], sym)} exited ~{f(px, sym)} "
                    f"after {pos['bars']}h. Result about {pos['R']:+.2f}R after fees.")
            st.setdefault("closed", []).append({**pos, "sym": sym}); st["closed"] = st["closed"][-50:]
            return None
    pos["R_now"] = s * (pos["last"] / pos["entry"] - 1) / pos["risk_pct"]
    if pos["stop"] != stop0:                 # tell the user to move the exchange stop (once per hourly check)
        locked = s * (pos["stop"] / pos["entry"] - 1) / pos["risk_pct"]
        al.send(f"{sym} STRATEGY 2 · MOVE STOP ({'long' if s > 0 else 'short'} from {f(pos['entry'], sym)}): "
                f"new stop {f(pos['stop'], sym)} (was {f(stop0, sym)}). It now locks in {locked:+.2f}R. "
                f"Price {f(pos['last'], sym)}, open {pos['R_now']:+.2f}R, held {pos['bars']}h of 72h. No take-profit: the trailing stop is the exit.")
    return pos


def bo_step(sym, bundle, st, al, out, rng_state, inputs=None):
    s = st.setdefault(sym, {"pos": None, "recent": [], "levels": {}, "scored_to": None})
    fut, spot, prem, met, fund, daily = inputs if inputs is not None else bo_inputs(sym)
    last = fut.index[-1]
    if s["scored_to"] == str(last): return s
    if s["pos"]: s["pos"] = manage(sym, s["pos"], fut, al, out, st)
    D = BL.features(fut, spot, prem, met, fund, daily)
    E, lv = BL.events(D, fut, spot, met, only_last=True)
    s["levels"] = {k: [None if pd.isna(h) else float(h), None if pd.isna(l) else float(l)] for k, (h, l) in lv.items()}
    s["atr"] = float(D.atr.iloc[-1]); s["scored_to"] = str(last)
    thr = bundle["thr"][sym]
    if not E.empty:
        E["score"] = BL.score(E, bundle)
        for _, e in E.iterrows():
            side = int(e.side); take = e.score >= thr and s["pos"] is None
            rec = {"t": str(last + pd.Timedelta(hours=1)), "side": side, "setup": e.setup, "what": BL.describe(e.setup, side),
                   "score": round(float(e.score), 3), "thr": round(thr, 3), "taken": bool(take), "price": float(D.close.iloc[-1])}
            if not take and e.score >= thr: rec["why_not"] = "a trade on this coin is already open"
            s["recent"] = ([rec] + s["recent"])[:30]
            if take:
                entry = float(D.close.iloc[-1]); atr = float(D.atr.iloc[-1]); stop = entry - side * 1.5 * atr
                same = sum(1 for k, v in st.items() if isinstance(v, dict) and v.get("pos") and v["pos"]["side"] == side)
                size = "full size (1% risk)" if same == 0 else f"split size: {100 // (1 + same)}% of normal risk ({same} other {'long' if side > 0 else 'short'} open)"
                s["pos"] = {"side": side, "entry": entry, "stop": float(stop), "best": entry, "risk_pct": 1.5 * atr / entry, "bars": 0, "stop_moves": 0,
                            "opened": rec["t"], "updated_to": str(last), "setup": e.setup, "score": rec["score"], "last": entry, "R_now": 0.0}
                warn = ""
                rs_ = rng_state.get(sym, {}); r = rs_.get("active"); lb = rs_.get("last_break")
                broke_active = r and pd.Timestamp(r["defined"]) <= last and (entry > r["U"] or entry < r["L"])
                if broke_active or (lb and pd.Timestamp(lb) >= last - pd.Timedelta(hours=1)): warn = "\n" + STRONG_RANGE_WARNING
                age = (pd.Timestamp.now(tz="UTC") - (last + pd.Timedelta(hours=1))).total_seconds() / 60
                if age > 10: warn += f"\nNote: this signal is from the {(last + pd.Timedelta(hours=1)).tz_convert(SYD):%H:%M} Sydney close, {age:.0f} min ago. Check price hasn't run away from the entry."
                txt = (f"{sym} STRATEGY 2 · TAKE BREAKOUT {'LONG' if side > 0 else 'SHORT'} now (ML score {e.score:.2f}, threshold {thr:.2f})\n"
                       f"Signal: {rec['what']}.\n"
                       f"Entry: market, about {f(entry, sym)}\n"
                       f"Stop: {f(stop, sym)} ({1.5 * atr / entry:.2%} away, 1.5x ATR)\n"
                       f"Then: trailing stop 5x ATR (I'll update it every hour), exit after 72h at most. No fixed target.\n"
                       f"Size: {size}.{warn}")
                png = out / f"{sym}_signal_{last:%Y%m%d_%H%M}.png"
                try: RA.chart(fut.iloc[-60:], None, sym, png, (last, entry, f"TAKE {'LONG' if side > 0 else 'SHORT'}", "#16a37a" if side > 0 else "#ff6f59"), tf="1h", stop=stop)
                except Exception: png = None
                al.send(txt, png)
                with open(out / "signals.csv", "a", encoding="utf-8") as fh:
                    fh.write(f"{rec['t']},{sym},{'long' if side > 0 else 'short'},{entry},{stop},{e.score:.3f},{thr:.3f},{e.setup}\n")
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
                    f"exited ~{f(done['exit'], sym)} after {done['bars'] / 4:.0f}h. Result about {done['R']:+.2f}R after fees.")
            st.setdefault("closed", []).append({**done, "sym": sym}); st["closed"] = st["closed"][-50:]
    PDL, PDH, PWL, PWH = MR.levels(df)
    s["levels"] = {"pday": [float(PDH[-1]), float(PDL[-1])], "pweek": [float(PWH[-1]), float(PWL[-1])]}
    fng = MR.fear_greed(); s["fng"] = fng
    try:                                    # positioning: paper flag only, and logged locally (Binance keeps only 30 days)
        posn = MR.positioning(RA, sym); s["positioning"] = posn
        new_file = not (out / "positioning_log.csv").exists()
        with open(out / "positioning_log.csv", "a", encoding="utf-8") as fh:
            if new_file: fh.write("time,symbol,top_account_ratio,top_account_z30,global_account_ratio,top_position_ratio,fear_greed_yesterday\n")
            fh.write(f"{posn['t']},{sym},{posn['top_acc']},{'' if posn['z30'] is None else round(posn['z30'], 3)},{posn['global_acc']},{posn['top_pos']},"
                     f"{'' if not fng else fng['value']}\n")
    except Exception as e:
        posn = None; s["positioning"] = {"error": str(e)[:200]}
    ev, pend = MR.detect(df, sym[:3], first=len(df) - 200, live=True)
    seen = set(); s["pending"] = []
    for p in pend:
        if (p["side"], p["t_p2"]) in seen: continue
        seen.add((p["side"], p["t_p2"])); s["pending"].append({**p, "where": lvl_text(p["lvl"], p["side"]), "blocked": MR.fng_block(p["side"], fng),
                                                               "flag": MR.pos_flag(p["side"], posn)})
    since = pd.Timestamp(s["scored_to"]) if s["scored_to"] else last - pd.Timedelta(minutes=15)
    for x in ev:
        if x["kind"] != "confirmed" or not x["at_level"] or not (since < x["t"] <= last): continue
        if any(r["t"] == str(x["t"] + pd.Timedelta(minutes=15)) and r["side"] == x["side"] for r in s["recent"]): continue
        side = x["side"]
        score = float(mr["booster"].predict(pd.DataFrame([x])[MR.FEATS].astype(float))[0]); thr = mr["thr"]
        fresh = x["t"] >= last - pd.Timedelta(minutes=15)                     # don't act on a signal more than one bar old
        blocked = MR.fng_block(side, fng); flag = MR.pos_flag(side, posn)
        take = score >= thr and s["pos"] is None and fresh and not blocked
        rec = {"t": str(x["t"] + pd.Timedelta(minutes=15)), "side": side, "where": lvl_text(x["lvl"], side), "score": round(score, 3),
               "thr": round(thr, 3), "taken": bool(take), "entry": float(x["entry"]), "stop": float(x["stop"]), "neck": float(x["neck"]),
               "fng": fng["value"] if fng else None, "pos_z": (posn or {}).get("z30"), "pos_flag": bool(flag)}
        if score >= thr and not take:
            rec["why_not"] = (blocked if blocked else "a Strategy 1 trade on this coin is already open" if s["pos"] else "signal is stale (desk was off)")
        s["recent"] = ([rec] + s["recent"])[:30]
        if score >= thr and blocked and fresh and s["pos"] is None:      # tell the user once, so a skipped setup isn't a mystery
            al.send(f"{sym} STRATEGY 1 · SKIPPED {'LONG' if side > 0 else 'SHORT'} (no trade): the {'W' if side > 0 else 'M'} at the {rec['where']} "
                    f"scored {score:.2f} (threshold {thr:.2f}), but {blocked}. In the backtest these trades lost money.")
        if score >= thr:                                                    # log every qualifying setup, taken or not, to keep score
            new_file = not (out / "mr_setups_log.csv").exists()
            with open(out / "mr_setups_log.csv", "a", encoding="utf-8") as fh:
                if new_file: fh.write("time,symbol,side,entry,stop,score,thr,level,taken,why_not,fear_greed,top_acc_z30,positioning_flag\n")
                fh.write(f"{rec['t']},{sym},{'long' if side > 0 else 'short'},{rec['entry']},{rec['stop']},{score:.4f},{thr:.4f},{x['lvl']},{take},"
                         f"\"{rec.get('why_not', '')}\",{rec['fng'] if rec['fng'] is not None else ''},{'' if rec['pos_z'] is None else round(rec['pos_z'], 3)},{bool(flag)}\n")
        if not take: continue
        entry, stop = float(x["entry"]), float(x["stop"]); risk = abs(entry - stop) / entry
        t_in = x["t"] + pd.Timedelta(minutes=15)
        exit_by = t_in + pd.Timedelta(hours=72); check_at = t_in + pd.Timedelta(hours=12)
        s["pos"] = {"side": side, "entry": entry, "stop": stop, "risk_pct": risk, "bars": 0, "opened": rec["t"], "exit_by": str(exit_by),
                    "check_at": str(check_at), "updated_to": str(last), "where": rec["where"], "neck": rec["neck"], "score": rec["score"],
                    "last": entry, "R_now": 0.0, "pos_flag": flag, "fng": rec["fng"]}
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
               f"Fear & Greed (yesterday): {fng['value'] if fng else 'unavailable, gate off'}"
               f"{' (' + fng['class'] + ')' if fng else ''}: passes the gate.\n"
               + (f"PAPER FLAG (not a block): {flag}. Note it, but trade as normal; this flag is being paper-tested until about Mar-Jun 2027.\n" if flag else
                  "Positioning: " + ("top-trader accounts are not leaning with this trade (no flag).\n" if posn and posn.get("z30") is not None else "not available.\n"))
               + f"Size: {MR.RISK}. {mr.get('bt', '')}{warn}")
        png = out / f"{sym}_mr_{last:%Y%m%d_%H%M}.png"
        try: RA.chart(df.iloc[-300:], None, sym, png, (x["t"], entry, f"S1 {'LONG' if side > 0 else 'SHORT'}", "#16a37a" if side > 0 else "#ff6f59"), stop=stop)
        except Exception: png = None
        al.send(txt, png)
        with open(out / "mr_signals.csv", "a", encoding="utf-8") as fh:
            fh.write(f"{rec['t']},{sym},{'long' if side > 0 else 'short'},{entry},{stop},{score:.4f},{thr:.4f},{x['lvl']},"
                     f"{rec['fng'] if rec['fng'] is not None else ''},{'' if rec['pos_z'] is None else round(rec['pos_z'], 3)},{bool(flag)}\n")
    s["scored_to"] = str(last)
    return s


# ---------------- dashboard ----------------
def write_dashboard(out, coins, rst, bst, recent15, feed, mst=None, mr_info=None):
    data = {"updated": datetime.now(timezone.utc).isoformat(), "coins": {}}
    for sym in coins:
        df = recent15.get(sym)
        # [time, open, high, low, close, volume, taker buy volume]  (the last two feed the order-flow display only)
        candles = [] if df is None else [[int(t.value // 10**9), round(r.open, 4), round(r.high, 4), round(r.low, 4), round(r.close, 4),
                                          round(r.volume, 3), round(r.taker_buy_volume, 3)] for t, r in df.iloc[-288:].iterrows()]
        b = bst.get(sym, {}); r = rst.get(sym, {}); m = (mst or {}).get(sym, {})
        data["coins"][sym] = {"candles": candles, "range": r.get("active"), "range_scores": r.get("last_scores"),
                              "pos": b.get("pos"), "recent": b.get("recent", [])[:12], "levels": b.get("levels", {}), "atr": b.get("atr"),
                              "mr": {"pos": m.get("pos"), "recent": m.get("recent", [])[:10], "pending": m.get("pending", [])[:6],
                                     "levels": m.get("levels", {}), "error": m.get("error"), "fng": m.get("fng"),
                                     "positioning": m.get("positioning")}}
    data["closed"] = bst.get("closed", [])[-20:]
    data["mr_closed"] = (mst or {}).get("closed", [])[-20:]
    data["mr_info"] = mr_info or {}
    data["feed"] = feed[-40:]
    tmp = out / "data.json.tmp"; tmp.write_text(json.dumps(data, default=str)); tmp.replace(out / "data.json")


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


def serve(folder, port, coins=()):
    from urllib.parse import urlparse, parse_qs

    class Quiet(SimpleHTTPRequestHandler):
        def log_message(self, *a, **k): pass          # keep the terminal for alerts, not page requests

        def end_headers(self):                        # never let the browser show a stale page or stale data
            self.send_header("Cache-Control", "no-store"); super().end_headers()

        def do_GET(self):
            u = urlparse(self.path)
            if u.path != "/klines": return super().do_GET()
            q = parse_qs(u.query); sym = q.get("sym", [""])[0]; tf = q.get("tf", [""])[0]
            if sym not in coins or tf not in TF_MIN:
                self.send_error(400, "unknown coin or timeframe"); return
            try:
                body = json.dumps(chart_klines(sym, tf)).encode(); code = 200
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
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--coins", nargs="+", default=["BTCUSDT", "ETHUSDT", "SOLUSDT"])
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--zone-alerts", action="store_true")
    ap.add_argument("--tg-token", default=os.getenv("TELEGRAM_TOKEN")); ap.add_argument("--tg-chat", default=os.getenv("TELEGRAM_CHAT_ID"))
    ap.add_argument("--out", default=str(Path.home() / "trading_desk"))
    ap.add_argument("--test-telegram", action="store_true", help="send one test message to Telegram and stop")
    a = ap.parse_args()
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
    print("Loading models...")
    rmodels = {s: {"booster": lgb.Booster(model_file=str(HERE / f"range_model_{s[:3].lower()}.txt")), **json.load(open(HERE / f"range_model_{s[:3].lower()}.json"))} for s in a.coins}
    bundle = joblib.load(HERE / "breakout_model.joblib")
    mr = None
    try:
        mj = json.load(open(HERE / "mr_model.json"))
        bt = mj.get("rules_backtest") or mj.get("walk_forward")          # rules_backtest = live exit + Fear & Greed rules (backtest_rules.py)
        mr = {"booster": lgb.Booster(model_file=str(HERE / "mr_model.txt")), "thr": mj["thr"], "bt": MR.backtest_text(bt)}
        mr_info = {"thr": mj["thr"], "trained_to": mj["trained_to"], "stats": bt, "risk": MR.RISK}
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
                if first and not (rs.get(sym) or {}).get("active"): rs.setdefault(sym, {})["scored_at"] = None
                RA.step(sym, rmodels[sym], rs, al, out, a.zone_alerts, recent=df)
                if first and rs[sym].get("scored_at") is None:          # started mid-hour: score the last completed hour now
                    h = df[(df.index + pd.Timedelta(minutes=15)).minute == 0]
                    RA.step(sym, rmodels[sym], rs, al, out, a.zone_alerts, recent=h)
                hour_closed = (df.index[-1] + pd.Timedelta(minutes=15)).minute == 0
                if hour_closed or first:
                    bo_step(sym, bundle, st["breakouts"], al, out, rs)
            except Exception as e:
                print(f"{sym}: error {e}")
            if mr:
                try:
                    mr_step(sym, mr, st["meanrev"], al, out, st["breakouts"]); st["meanrev"][sym].pop("error", None)
                except Exception as e:
                    print(f"{sym}: strategy 1 error {e}"); st["meanrev"].setdefault(sym, {})["error"] = str(e)
        st["ranges"] = {k: v for k, v in st["ranges"].items()}
        json.dump(st, open(sf, "w"), default=str, indent=1)
        write_dashboard(out, a.coins, st["ranges"], st["breakouts"], recent15, al.items, st["meanrev"], mr_info)
        first = False
        now = datetime.now(timezone.utc)
        nxt = now.replace(minute=now.minute - now.minute % 15, second=40, microsecond=0)
        while nxt <= now: nxt += timedelta(minutes=15)
        time.sleep(max(20, (nxt - now).total_seconds()))


if __name__ == "__main__":
    main()
