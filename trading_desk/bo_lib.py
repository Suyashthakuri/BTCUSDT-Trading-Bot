"""Breakout model features, shared by training replay and live use.
Same formulas as build_features.build (1h) and multi_breakout.events, rewritten to take data frames instead of files.

Inputs (all indexed by UTC bar OPEN time):
  fut   1h futures candles: open high low close volume quote_volume count taker_buy_volume
  spot  1h spot candles:    open high low close volume quote_volume count taker_buy_volume
  prem  1h premium-index close (Series)
  met   5m metrics: sum_open_interest, count_toptrader_long_short_ratio, sum_toptrader_long_short_ratio,
        count_long_short_ratio, sum_taker_long_short_vol_ratio
  fund  settled funding rates (Series, index = funding time)
"""
import numpy as np, pandas as pd

LEVELS = ("r24h", "r3d", "r7d", "pday", "pweek", "asia")
LEVEL_WORDS = {"asia": "Asia-session", "pday": "previous-day", "pweek": "previous-week", "r24h": "24-hour", "r3d": "3-day", "r7d": "7-day"}
DIRECTIONAL = ("ret_", "dist_ema", "fut_flow", "spot_flow", "cvd", "flow_div", "premium", "funding", "taker_ls", "body", "range_pos",
               "d_ret", "d_sma", "oi_vs_price")


def features(fut, spot, prem, met, fund, daily=None):
    d = fut.copy(); c = d.close; lr = np.log(c).diff()
    pc = c.shift(); tr = pd.concat([d.high - d.low, (d.high - pc).abs(), (d.low - pc).abs()], axis=1).max(axis=1)
    d["atr"] = tr.ewm(alpha=1 / 14, adjust=False).mean()
    F = pd.DataFrame(index=d.index)
    for k in [1, 3, 6, 12, 24, 48, 96, 288]: F[f"ret_{k}"] = c.pct_change(k)
    for k in [12, 48, 288]: F[f"vol_{k}"] = lr.rolling(k).std()
    F["vol_ratio"] = F.vol_12 / F.vol_288
    F["atr_pct"] = d.atr / c
    for k in [20, 60, 240]: F[f"dist_ema{k}"] = c / c.ewm(span=k, adjust=False).mean() - 1
    delta = c.diff(); up = delta.clip(lower=0).ewm(alpha=1 / 14, adjust=False).mean(); dn = (-delta.clip(upper=0)).ewm(alpha=1 / 14, adjust=False).mean()
    F["rsi14"] = 100 - 100 / (1 + up / dn)
    for k in [24, 96]:
        hi = d.high.rolling(k).max(); lo = d.low.rolling(k).min(); F[f"range_pos_{k}"] = (c - lo) / (hi - lo)
    F["vol_z"] = (d.volume - d.volume.rolling(288).mean()) / d.volume.rolling(288).std()
    F["body"] = (c - d.open) / d.atr
    F["upper_wick"] = (d.high - np.maximum(c, d.open)) / d.atr
    F["lower_wick"] = (np.minimum(c, d.open) - d.low) / d.atr
    F["hour"] = d.index.hour; F["dow"] = d.index.dayofweek

    def imbalance(df, k):
        b = df.taker_buy_volume.rolling(k).sum(); v = df.volume.rolling(k).sum(); return (2 * b - v) / v
    sp = spot.reindex(d.index)
    for k in [1, 3, 12, 48]:
        F[f"fut_flow_{k}"] = imbalance(d, k); F[f"spot_flow_{k}"] = imbalance(sp, k)
    F["flow_div_12"] = F.spot_flow_12 - F.fut_flow_12
    cvd = (2 * d.taker_buy_volume - d.volume)
    F["cvd_z_48"] = cvd.rolling(48).sum() / d.volume.rolling(48).sum()
    F["spot_share"] = sp.quote_volume.rolling(12).sum() / (sp.quote_volume.rolling(12).sum() + d.quote_volume.rolling(12).sum())
    F["spot_perp_spread"] = sp.close / c - 1
    p = prem.reindex(d.index).ffill()
    F["premium"] = p
    F["premium_z"] = (p - p.rolling(288).mean()) / p.rolling(288).std()
    F["premium_chg_12"] = p - p.shift(12)
    m = met.reindex(d.index).ffill(limit=3).shift(1)
    oi = m.sum_open_interest
    for k in [3, 12, 48, 288]: F[f"oi_chg_{k}"] = oi.pct_change(k)
    F["oi_vs_price_12"] = F.oi_chg_12 - F.ret_12
    F["top_ls_acct"] = m.count_toptrader_long_short_ratio
    F["top_ls_pos"] = m.sum_toptrader_long_short_ratio
    F["global_ls"] = m.count_long_short_ratio
    F["taker_ls_ratio"] = np.log(m.sum_taker_long_short_vol_ratio)
    for col in ["top_ls_pos", "global_ls"]: F[f"{col}_chg_48"] = F[col].pct_change(48)
    F["flush_12"] = -F.oi_chg_12.clip(upper=0) * F.ret_12.abs() * 1e4
    # funding: last settled rate; z-score over 30 days of hourly bars (288*30 = 8640 bars), computed on a long hourly grid
    fs = fund.copy(); fs.index = fs.index.floor("1h"); fs = fs[~fs.index.duplicated(keep="last")].sort_index()
    grid = pd.date_range(min(fs.index.min(), d.index.min()), d.index.max(), freq="1h", tz="UTC")
    fg = fs.reindex(grid).ffill()
    fz = (fg - fg.rolling(288 * 30).mean()) / fg.rolling(288 * 30).std()
    F["funding"] = fg.reindex(d.index); F["funding_z"] = fz.reindex(d.index)
    day = c.resample("1D").last() if daily is None else daily
    F["d_sma200"] = (day / day.rolling(200).mean() - 1).shift(1).reindex(d.index, method="ffill")
    F["d_ret7"] = (day.pct_change(7).shift(1)).reindex(d.index, method="ffill")
    out = pd.concat([d[["open", "high", "low", "close", "volume", "atr"]], F.astype(np.float32)], axis=1).replace([np.inf, -np.inf], np.nan)
    return out


def events(D, fut, spot, met, only_last=False):
    """Breakout events on the 1h frame D (from features). fut/spot: 1h candles with volume, taker_buy_volume, count."""
    idx = D.index; n = len(D)
    o, h, l, c, a = [D[k].values.astype(float) for k in ["open", "high", "low", "close", "atr"]]
    hour = idx.hour.values
    Hs, Ls = pd.Series(h), pd.Series(l)
    dkey = pd.Series(idx.floor("D").asi8, index=idx)
    wk = (idx - pd.to_timedelta(idx.dayofweek, unit="D")).floor("D"); wkey = pd.Series(wk.asi8, index=idx)
    dg = D.groupby(dkey.values).agg(H=("high", "max"), L=("low", "min")); wg = D.groupby(wkey.values).agg(H=("high", "max"), L=("low", "min"))
    asia = D[hour < 7].groupby(dkey.values[hour < 7]).agg(H=("high", "max"), L=("low", "min"))
    lev = {}
    for N, lab in ((24, "r24h"), (72, "r3d"), (168, "r7d")):
        lev[lab] = (Hs.rolling(N).max().shift(1).values, Ls.rolling(N).min().shift(1).values, None)
    lev["pday"] = (dkey.map(dg.H.shift(1)).values, dkey.map(dg.L.shift(1)).values, dkey)
    lev["pweek"] = (wkey.map(wg.H.shift(1)).values, wkey.map(wg.L.shift(1)).values, wkey)
    ash = dkey.map(asia.H).values.astype(float); asl = dkey.map(asia.L).values.astype(float)
    ash[(hour < 7) | (hour >= 21)] = np.nan; asl[(hour < 7) | (hour >= 21)] = np.nan
    lev["asia"] = (ash, asl, dkey)
    rows = []; levels_px = {}
    with np.errstate(invalid="ignore"):
        for lab, (H, L, key) in lev.items():
            levels_px[lab] = (H[-1], L[-1])
            for side, cond, lv in ((1, c > H, H), (-1, c < L, L)):
                fresh = cond & ~np.r_[False, cond[:-1]]
                if key is not None:
                    fresh = cond & (pd.Series(cond.astype(int)).groupby(key.values).cumsum().values == 1)
                ii = np.flatnonzero(fresh)
                if only_last: ii = ii[ii == n - 1]
                for i in ii: rows.append((i, side, lab, (c[i] - lv[i]) * side / a[i], lv[i]))
    E = pd.DataFrame(rows, columns=["i", "side", "setup", "break_strength", "level"])
    if E.empty: return E, levels_px
    E = E.groupby(["i", "side"]).agg(setup=("setup", lambda s: "+".join(sorted(s))), break_strength=("break_strength", "max"),
                                     levels=("level", lambda s: list(s))).reset_index()
    for lab in lev: E[f"set_{lab}"] = E.setup.str.contains(lab).astype(int)
    E["n_levels"] = E[[f"set_{k}" for k in lev]].sum(axis=1)
    for N in (24, 168):
        w = (Hs.rolling(N).max().shift(1) - Ls.rolling(N).min().shift(1)) / pd.Series(a); E[f"range_width_{N}"] = w.values[E.i]
    feat_cols = [col for col in D.columns if col not in ("open", "high", "low", "close", "volume", "atr")]
    for col in feat_cols:
        v = D[col].values[E.i]; E[col] = v * E.side if col.startswith(DIRECTIONAL) else v
    E["rsi_aligned"] = (D.rsi14.values[E.i] - 50) * E.side
    E["date"] = idx[E.i]
    fd = (2 * fut.taker_buy_volume - fut.volume).reindex(idx).fillna(0).values
    vol = fut.volume.reindex(idx).fillna(0).values; cnt = fut["count"].reindex(idx).fillna(0).values
    sdl = (2 * spot.taker_buy_volume - spot.volume).reindex(idx).fillna(0).values
    oi = met.sum_open_interest.resample("1h").last().reindex(idx).ffill().shift(1).values
    dl = fd
    absd = pd.Series(np.abs(dl)).rolling(720, min_periods=168).mean().values
    vavg = pd.Series(vol).rolling(720, min_periods=168).mean().values; cavg = pd.Series(cnt).rolling(720, min_periods=168).mean().values
    sabsd = pd.Series(np.abs(sdl)).rolling(720, min_periods=168).mean().values
    i = E.i.values; s = E.side.values; new = {}
    new["of_bo_delta"] = dl[i] / absd[i] * s; new["of_bo_vol_x"] = vol[i] / vavg[i]; new["of_bo_trades_x"] = cnt[i] / cavg[i]
    new["of_bo_spot_delta"] = sdl[i] / sabsd[i] * s; new["of_spot_led"] = new["of_bo_spot_delta"] - new["of_bo_delta"]
    for w in (6, 24, 72):
        leg = pd.Series(dl).rolling(w).sum().values
        new[f"of_delta_{w}h"] = leg[i] / (absd[i] * np.sqrt(w)) * s
        new[f"of_cvd_div_{w}h"] = new[f"of_delta_{w}h"] - (c[i] - c[np.maximum(i - w, 0)]) / (a[i] * np.sqrt(w)) * s
    for w in (24, 168):
        new[f"of_range_vol_{w}"] = pd.Series(vol).rolling(w).mean().shift(1).values[i] / vavg[i]
    for w in (6, 24, 72, 168):
        new[f"oi_build_{w}h"] = oi[i] / oi[np.maximum(i - w, 0)] - 1
    new["oi_build_vs_price_24h"] = new["oi_build_24h"] * 100 - np.abs((c[i] - c[np.maximum(i - 24, 0)]) / c[i]) * 100
    new["funding_chg_24h"] = (D.funding.values[i] - D.funding.values[np.maximum(i - 24, 0)]) * s
    new["premium_jump"] = (D.premium.values[i] - pd.Series(D.premium.values).rolling(24).mean().values[i]) * s
    tests = np.zeros(len(E)); since = np.zeros(len(E))
    for k, (ii, ss) in enumerate(zip(i, s)):
        lo = max(ii - 72, 0); seg_h, seg_l = h[lo:ii], l[lo:ii]
        if len(seg_h) == 0: continue
        if ss == 1: lvl = seg_h.max(); tests[k] = np.sum(seg_h >= lvl * 0.9985); since[k] = ii - (lo + np.argmax(seg_h))
        else: lvl = seg_l.min(); tests[k] = np.sum(seg_l <= lvl * 1.0015); since[k] = ii - (lo + np.argmin(seg_l))
    new["level_tests_72h"] = tests; new["bars_since_range_extreme"] = since
    E = pd.concat([E, pd.DataFrame(new, index=E.index)], axis=1).replace([np.inf, -np.inf], np.nan)
    return E, levels_px


def score(E, bundle):
    X = E[bundle["cols"]].astype(np.float32).values
    se = np.mean([m.predict_proba(X)[:, 1] for m in bundle["models"]["et"]], axis=0)
    sr = bundle["models"]["rf"].predict_proba(X)[:, 1]
    return (se + sr) / 2


def describe(setup, side):
    lv = [LEVEL_WORDS[x] for x in setup.split("+") if x in LEVEL_WORDS]
    return f"1h candle closed {'above' if side > 0 else 'below'} the " + ", ".join(lv) + (" highs" if side > 0 else " lows") if len(lv) > 1 else \
        f"1h candle closed {'above' if side > 0 else 'below'} the {lv[0]} {'high' if side > 0 else 'low'}"
