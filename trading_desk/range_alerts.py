"""
RANGE ALERTS - BTCUSDT, ETHUSDT, SOLUSDT (Binance USDT-M perpetuals)

1. DEFINES THE RANGE. At the close of every hour the machine-learning model scores the 6h, 12h, 24h and 48h ranges
   ("will price stay inside for the next 12 hours?"). The narrowest range that is 0.6-5% wide and has a hold
   probability of at least 80% becomes the ACTIVE RANGE. You get an alert with top, bottom, buy zone, sell zone,
   middle and the breakout levels.
2. ALERTS THE BREAKOUT. Every 15 minutes it checks the closed candle. A close more than 15% of the range width
   beyond the top or bottom is a confirmed breakout, and you get an alert with a chart.
   Backtest (2022-26): after a confirmed break of a strong BTC range, about 55% went back inside within 12h and
   about 20% ran another full range width, so a break of a strong range is often a false break.
Optional: an alert when price first enters the buy or sell zone (for order-flow fades).

Setup (once):  pip install requests pandas numpy lightgbm matplotlib
               keep range_lib.py and the range_model_*.txt / *.json files in the same folder as this script
Run:           python range_alerts.py                       (all three coins, runs every 15 minutes)
               python range_alerts.py --coins BTCUSDT       (one coin)
               python range_alerts.py --zone-alerts         (also alert on buy/sell zone touches)
               python range_alerts.py --once                (one check, then stop)
Telegram:      set TELEGRAM_TOKEN and TELEGRAM_CHAT_ID (environment variables), or --tg-token / --tg-chat
Output:        <your user folder>/range_map  (charts, alerts.log, range_history.csv, range_state.json)
"""
import argparse, json, os, sys, time
from datetime import datetime, timezone, timedelta
from pathlib import Path

import numpy as np
import pandas as pd
import requests

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import range_lib as RL

FAPI = "https://fapi.binance.com"
SYD = "Australia/Sydney"
MIN_W, MAX_W, STRONG = 0.006, 0.05, 0.80
ZONE, BUFFER, VALID_H = 0.15, 0.15, 12
NAMES = {24: "6h", 48: "12h", 96: "24h", 192: "48h"}
DEC = {"BTCUSDT": 0, "ETHUSDT": 2, "SOLUSDT": 2, "BNBUSDT": 2, "XRPUSDT": 4, "DOGEUSDT": 5, "LINKUSDT": 3, "AVAXUSDT": 3}
BREAK_ODDS = {"BTCUSDT": "Past breaks of strong BTC ranges: about 55% went back inside within 12h, about 20% ran another full range width.",
              "ETHUSDT": "Past breaks of strong ETH ranges: about 43% went back inside within 12h, about 23% ran another full range width.",
              "SOLUSDT": "Strong SOL ranges rarely form, so there are too few past breaks to give odds."}
S = requests.Session(); S.headers["User-Agent"] = "range-alerts/1.0"


# ---------------- Binance data ----------------
def get(path, params):
    for attempt in range(4):
        try:
            r = S.get(FAPI + path, params=params, timeout=20); r.raise_for_status(); return r.json()
        except Exception as e:
            if attempt == 3: raise RuntimeError(f"Binance request failed: {path} {e}")
            time.sleep(2 * (attempt + 1))


def klines(sym, path, interval, bars):
    out, end = [], None
    while len(out) < bars:
        p = {"symbol": sym, "interval": interval, "limit": min(1500, bars)}
        if end: p["endTime"] = end
        chunk = get(path, p)
        if not chunk: break
        out = chunk + out; end = chunk[0][0] - 1
        if len(chunk) < p["limit"]: break
    return out[-bars:]


def to_df(k):
    df = pd.DataFrame(k, columns=["t", "open", "high", "low", "close", "volume", "ct", "qv", "n", "taker_buy_volume", "tbq", "i"])
    df.index = pd.to_datetime(df.t, unit="ms", utc=True)
    return df[["open", "high", "low", "close", "volume", "taker_buy_volume"]].astype(float)


def closed(df):
    return df[df.index + pd.Timedelta(minutes=15) <= pd.Timestamp.now(tz="UTC")]


def fetch_full(sym):
    """~34 days of closed 15m bars with taker volume, open interest and premium; plus funding and daily closes."""
    df = closed(to_df(klines(sym, "/fapi/v1/klines", "15m", 3300)))
    pk = klines(sym, "/fapi/v1/premiumIndexKlines", "15m", 3300)
    prem = pd.Series([float(r[4]) for r in pk], index=pd.to_datetime([r[0] for r in pk], unit="ms", utc=True))
    df["premium"] = prem.reindex(df.index).ffill(limit=4)
    rows, end = [], None
    for _ in range(8):                                    # Binance keeps ~30 days of open-interest history
        p = {"symbol": sym, "period": "15m", "limit": 500}
        if end: p["endTime"] = end
        try: chunk = get("/futures/data/openInterestHist", p)
        except RuntimeError: break
        if not chunk: break
        rows = chunk + rows; end = int(chunk[0]["timestamp"]) - 1
        if len(chunk) < 500: break
    oi = pd.Series([float(r["sumOpenInterest"]) for r in rows], index=pd.to_datetime([int(r["timestamp"]) for r in rows], unit="ms", utc=True))
    oi = oi[~oi.index.duplicated()].sort_index()
    df["oi"] = oi.resample("15min", label="left", closed="left").last().reindex(df.index).ffill(limit=4)
    fr = get("/fapi/v1/fundingRate", {"symbol": sym, "limit": 1000})
    funding = pd.Series([float(r["fundingRate"]) for r in fr], index=pd.to_datetime([int(r["fundingTime"]) for r in fr], unit="ms", utc=True).floor("min"))
    dk = klines(sym, "/fapi/v1/klines", "1d", 400)
    daily = pd.Series([float(r[4]) for r in dk], index=pd.to_datetime([r[0] for r in dk], unit="ms", utc=True))
    return df, funding, daily[daily.index < df.index[-1].floor("D")]


def fetch_recent(sym, bars=200):
    return closed(to_df(klines(sym, "/fapi/v1/klines", "15m", bars)))


# ---------------- model ----------------
def score(df, funding, daily, model):
    F = RL.bar_features(df, funding, daily)
    t = int(RL.decision_positions(df.index)[-1])          # last completed hour
    B = RL.box_rows(df, F, [t])
    B["p"] = model["booster"].predict(B[model["features"]].astype(np.float32).values)
    B["name"] = B.N.map(NAMES)
    return B, df.index[t] + pd.Timedelta(minutes=15), float(df.close.iloc[t])


def best_range(B):
    ok = B[(B.p >= STRONG) & (B.width_pct >= MIN_W) & (B.width_pct <= MAX_W)].sort_values("width_pct")
    return None if ok.empty else ok.iloc[0]


# ---------------- messages ----------------
def f(x, sym): return f"{x:,.{DEC.get(sym, 4)}f}"


def msg_defined(sym, r, asof):
    U, L = r["U"], r["L"]; W = U - L
    return (f"{sym} RANGE DEFINED ({r['name']}, hold probability {r['p']:.0%})\n"
            f"Top {f(U, sym)}  |  sell zone {f(U - ZONE * W, sym)}-{f(U, sym)}\n"
            f"Middle {f(L + W / 2, sym)}\n"
            f"Bottom {f(L, sym)}  |  buy zone {f(L, sym)}-{f(L + ZONE * W, sym)}\n"
            f"Width {W / L:.2%}. Breakout if a 15m candle closes above {f(U + BUFFER * W, sym)} or below {f(L - BUFFER * W, sym)}.\n"
            f"Valid until {(pd.Timestamp(r['expires'])).tz_convert(SYD):%a %d %b %H:%M} Sydney.\n"
            f"Fade only with order-flow confirmation; stops beyond {f(L - 0.25 * W, sym)} / {f(U + 0.25 * W, sym)}.")


def msg_break(sym, r, side, close, t):
    U, L = r["U"], r["L"]
    word = "UP" if side > 0 else "DOWN"; lvl = U if side > 0 else L
    return (f"{sym} BREAKOUT {word} of the {r['name']} range {f(L, sym)}-{f(U, sym)} (it had {r['p']:.0%} hold probability)\n"
            f"15m candle closed at {f(close, sym)} at {t.tz_convert(SYD):%H:%M} Sydney.\n"
            f"{BREAK_ODDS[sym]}\n"
            f"Watch: if price closes back {'below' if side > 0 else 'above'} {f(lvl, sym)} it was a false break (fade back into the range); "
            f"if it holds {'above' if side > 0 else 'below'}, the breakout is real.")


def msg_zone(sym, r, side):
    U, L = r["U"], r["L"]; W = U - L
    z = f"BUY zone {f(L, sym)}-{f(L + ZONE * W, sym)}" if side > 0 else f"SELL zone {f(U - ZONE * W, sym)}-{f(U, sym)}"
    return f"{sym} entered the {z} of the {r['name']} range ({r['p']:.0%}). Check order flow (absorption, delta divergence) before fading."


# ---------------- chart ----------------
def chart(df, r, sym, path, event=None, tf="15m", stop=None):
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt; import matplotlib.dates as mdates
    d = df[df.index > df.index[-1] - pd.Timedelta(hours=48 if tf == "15m" else 72)]
    fig, ax = plt.subplots(figsize=(11, 5.5)); fig.patch.set_facecolor("#131722"); ax.set_facecolor("#131722")
    x = mdates.date2num(d.index.tz_convert(SYD).to_pydatetime()); w = (x[1] - x[0]) * 0.7 if len(x) > 1 else 0.007
    up = d.close >= d.open
    ax.vlines(x, d.low, d.high, color=np.where(up, "#26a69a", "#ef5350"), lw=0.8)
    ax.bar(x, (d.close - d.open).abs().clip(lower=d.close * 1e-5), bottom=np.minimum(d.open, d.close), width=w, color=np.where(up, "#26a69a", "#ef5350"))
    if r:
        U, L = r["U"], r["L"]; W = U - L
        x0 = mdates.date2num(pd.Timestamp(r["start"]).tz_convert(SYD).to_pydatetime()); x1 = mdates.date2num(pd.Timestamp(r["expires"]).tz_convert(SYD).to_pydatetime())
        ax.fill_between([x0, x1], L, U, color="#12a5b8", alpha=0.10, lw=0)
        ax.fill_between([x0, x1], L, L + ZONE * W, color="#16a37a", alpha=0.25, lw=0)
        ax.fill_between([x0, x1], U - ZONE * W, U, color="#ff6f59", alpha=0.25, lw=0)
        ax.hlines([L, U], x0, x1, color="#12a5b8", lw=1.6); ax.hlines(L + W / 2, x0, x1, color="#12a5b8", lw=1, ls="--")
        ax.hlines([U + BUFFER * W, L - BUFFER * W], x0, x1, color="#f0b90b", lw=0.9, ls=":")
        ax.text(x0, U, f" {r['name']} range  p={r['p']:.0%}", color="#12a5b8", va="bottom", fontsize=9)
        ax.text(x1, U + BUFFER * W, " breakout level", color="#f0b90b", va="center", fontsize=8)
        ax.text(x1, L - BUFFER * W, " breakout level", color="#f0b90b", va="center", fontsize=8)
        ax.set_xlim(x[0], max(x[-1], x1) + 0.08)
    if stop is not None:
        ax.axhline(stop, color="#ff6f59", lw=1.2, ls="--"); ax.text(x[-1], stop, " stop", color="#ff6f59", va="center", fontsize=8)
    if event:
        t, px_, lab, col = event; xe = mdates.date2num(t.tz_convert(SYD).to_pydatetime())
        ax.annotate(lab, (xe, px_), xytext=(0, 28 if "UP" in lab else -32), textcoords="offset points", ha="center", color="white", fontsize=9,
                    bbox=dict(boxstyle="round,pad=0.3", fc=col, ec=col), arrowprops=dict(arrowstyle="-", color=col))
    ax.tick_params(colors="#b2b5be", labelsize=8); [s.set_color("#2a2e39") for s in ax.spines.values()]
    ax.grid(color="#2a2e39", lw=0.5); ax.yaxis.tick_right()
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%d %b %H:%M", tz=d.index.tz_convert(SYD).tz))
    ax.set_title(f"{sym} {tf}  ·  {(d.index[-1] + (d.index[-1] - d.index[-2])).tz_convert(SYD):%a %d %b %H:%M} Sydney", color="#d1d4dc", loc="left", fontsize=11)
    fig.tight_layout(); fig.savefig(path, dpi=110, facecolor=fig.get_facecolor()); plt.close(fig)


# ---------------- alerts ----------------
class Alerter:
    def __init__(self, a, out):
        self.a, self.out = a, out

    def send(self, text, png=None):
        stamp = datetime.now(timezone.utc).astimezone().strftime("%Y-%m-%d %H:%M")
        print(f"\n[{stamp}] ALERT\n{text}" + (f"\nchart: {png}" if png else ""))
        with open(self.out / "alerts.log", "a", encoding="utf-8") as fh: fh.write(f"[{stamp}]\n{text}\n\n")
        if self.a.tg_token and self.a.tg_chat:
            try:
                api = f"https://api.telegram.org/bot{self.a.tg_token}"
                if png and len(text) <= 1000:
                    with open(png, "rb") as fh:
                        r = requests.post(f"{api}/sendPhoto", data={"chat_id": self.a.tg_chat, "caption": text}, files={"photo": fh}, timeout=30)
                else:                                   # full text first (captions are cut at 1024 characters), then the chart
                    r = requests.post(f"{api}/sendMessage", data={"chat_id": self.a.tg_chat, "text": text[:4000]}, timeout=20)
                    if png:
                        with open(png, "rb") as fh:
                            requests.post(f"{api}/sendPhoto", data={"chat_id": self.a.tg_chat, "caption": text.split(chr(10))[0][:1000]}, files={"photo": fh}, timeout=30)
                if not r.ok: print("Telegram failed:", r.status_code, r.text[:200])
            except Exception as e:
                print("Telegram failed:", e)


def step(sym, model, st, al, out, zone_alerts, full=None, recent=None):
    """One 15-minute check for one coin. `full` / `recent` let a test feed historical data instead of Binance."""
    s = st.setdefault(sym, {})
    for k in ("active", "checked_to", "scored_at"): s.setdefault(k, None)   # state may be partial (e.g. {"scored_at": None} set on start)
    df = recent if recent is not None else fetch_recent(sym)
    last = df.index[-1]
    # 1) breakout / zone / expiry checks on every bar closed since the last check
    r = s["active"]
    if r:
        U, L = r["U"], r["L"]; W = U - L
        since = pd.Timestamp(s["checked_to"]) if s["checked_to"] else pd.Timestamp(r["defined"]) - pd.Timedelta(minutes=15)
        for t, bar in df[df.index > since].iterrows():
            tc = t + pd.Timedelta(minutes=15)
            if tc > pd.Timestamp(r["expires"]):
                print(f"{sym}: {r['name']} range expired without a breakout"); s["active"] = None; break
            side = 1 if bar.close > U + BUFFER * W else (-1 if bar.close < L - BUFFER * W else 0)
            if side:
                png = out / f"{sym}_breakout_{tc:%Y%m%d_%H%M}.png"
                chart(df, r, sym, png, (t, bar.close, f"BREAKOUT {'UP' if side > 0 else 'DOWN'}", "#16a37a" if side > 0 else "#ff6f59"))
                al.send(msg_break(sym, r, side, bar.close, tc), png); s["active"] = None; s["last_break"] = str(tc); break
            if zone_alerts:
                for zs in (1, -1):
                    hit = bar.low <= L + ZONE * W if zs > 0 else bar.high >= U - ZONE * W
                    if hit and not r["zone"].get(str(zs)):
                        r["zone"][str(zs)] = True; al.send(msg_zone(sym, r, zs))
    s["checked_to"] = str(last)
    # 2) at each hour close: run the model, report, define a new range if none is active
    hour_done = (last + pd.Timedelta(minutes=15)).minute == 0
    if hour_done and s["scored_at"] != str(last):
        dfF, funding, daily = full if full is not None else fetch_full(sym)
        B, asof, price = score(dfF, funding, daily, model)
        s["scored_at"] = str(last)
        s["last_scores"] = [{"name": n_, "U": float(u_), "L": float(l_), "w": float(w_), "p": float(p_)} for n_, u_, l_, w_, p_ in zip(B.name, B.U, B.L, B.width_pct, B.p)]
        line = "  ".join(f"{n} {p:.0%}" for n, p in zip(B.name, B.p))
        print(f"{sym} {asof.tz_convert(SYD):%d %b %H:%M} Sydney  price {f(price, sym)}  |  hold probability: {line}")
        hist = out / "range_history.csv"
        B.assign(sym=sym, asof_utc=asof, price=price)[["sym", "asof_utc", "price", "name", "L", "U", "width_pct", "p"]].to_csv(hist, mode="a", header=not hist.exists(), index=False)
        if s["active"] is None:
            b = best_range(B)
            if b is not None:
                r = {"name": b["name"], "U": float(b.U), "L": float(b.L), "p": float(b.p), "defined": str(asof),
                     "start": str(asof - pd.Timedelta(minutes=15 * int(b.N))), "expires": str(asof + pd.Timedelta(hours=VALID_H)), "zone": {}}
                s["active"] = r; s["checked_to"] = str(last)
                png = out / f"{sym}_range_{asof:%Y%m%d_%H%M}.png"; chart(dfF, r, sym, png)
                al.send(msg_defined(sym, r, asof), png)
    return s


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--coins", nargs="+", default=["BTCUSDT", "ETHUSDT", "SOLUSDT"])
    ap.add_argument("--zone-alerts", action="store_true", help="also alert when price first enters the buy or sell zone")
    ap.add_argument("--once", action="store_true", help="run one check and stop")
    ap.add_argument("--tg-token", default=os.getenv("TELEGRAM_TOKEN")); ap.add_argument("--tg-chat", default=os.getenv("TELEGRAM_CHAT_ID"))
    ap.add_argument("--out", default=str(Path.home() / "range_map"))
    a = ap.parse_args()
    import lightgbm as lgb
    models = {}
    for sym in a.coins:
        k = sym[:3].lower()
        models[sym] = {"booster": lgb.Booster(model_file=str(HERE / f"range_model_{k}.txt")), **json.load(open(HERE / f"range_model_{k}.json"))}
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    sf = out / "range_state.json"
    st = json.load(open(sf)) if sf.exists() else {}
    al = Alerter(a, out)
    print(f"Watching {', '.join(a.coins)}. Checks every 15 minutes; the model runs at each hour close. Alerts also go to {out / 'alerts.log'}")
    first = True
    while True:
        for sym in a.coins:
            try:
                s = st.get(sym, {})
                if first and not s.get("active"): s["scored_at"] = None   # score straight away on start
                st[sym] = s
                step(sym, models[sym], st, al, out, a.zone_alerts)
                if first and st[sym].get("active") is None and st[sym].get("scored_at") is None:
                    # started mid-hour: run the model now on the last completed hour
                    df = fetch_recent(sym, 8); df = df[(df.index + pd.Timedelta(minutes=15)).minute == 0]
                    if len(df): step(sym, models[sym], st, al, out, a.zone_alerts, recent=df)
            except Exception as e:
                print(f"{sym}: error {e}")
        json.dump(st, open(sf, "w"), indent=1)
        first = False
        if a.once: break
        now = datetime.now(timezone.utc)
        nxt = now.replace(minute=now.minute - now.minute % 15, second=30, microsecond=0)
        while nxt <= now: nxt += timedelta(minutes=15)
        time.sleep(max(20, (nxt - now).total_seconds()))


if __name__ == "__main__":
    main()
