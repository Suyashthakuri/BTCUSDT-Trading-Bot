"""Shared feature code for the BTC range model - used for BOTH training and the live range map,
so live numbers are computed exactly like in the backtest.

Input frame (15-minute bars, UTC index, bar labelled by its OPEN time):
    open, high, low, close, volume, taker_buy_volume, oi (sum open interest), premium (premium index close)
plus a funding Series (8h settlements, index = settlement time) and a daily close Series.
"""
import numpy as np
import pandas as pd

NS = (24, 48, 96, 192)          # 6h, 12h, 24h, 48h boxes (15m bars)
F_FWD = 48                      # label horizon: 12h
OVER = 0.15                     # box 'holds' if price never goes > 15% of width beyond an edge
BAR_FEATS = ["vol_12", "vol_48", "vol_288", "vol_ratio", "atr_pct", "rsi14", "vol_z", "oi_chg_12", "oi_chg_48", "oi_z",
             "funding", "funding_z", "premium_z", "d_sma200", "d_ret7", "ret_48", "ret_96", "hour", "dow", "fut_flow_48"]
BOX_FEATS = ["N", "width_pct", "width_atr", "pos_in_box", "touch_top", "touch_bot", "bars_since_high", "bars_since_low",
             "width_vs_4N", "eff_ratio", "slope_norm", "cvd_balance", "vol_trend", "adx_1h", "bbw_pct", "touch_balance"]
FEATURES = BOX_FEATS + BAR_FEATS


def bar_features(df, funding, daily_close):
    """Per-bar context features (no look-ahead: everything uses data up to the bar's close)."""
    c = df.close; lr = np.log(c).diff(); idx = df.index
    pc = c.shift(); tr = pd.concat([df.high - df.low, (df.high - pc).abs(), (df.low - pc).abs()], axis=1).max(axis=1)
    atr = tr.ewm(alpha=1 / 14, adjust=False).mean()
    F = pd.DataFrame(index=idx)
    F["atr"] = atr
    for k in (12, 48, 288):
        F[f"vol_{k}"] = lr.rolling(k).std()
    F["vol_ratio"] = F.vol_12 / F.vol_288
    F["atr_pct"] = atr / c
    d = c.diff(); up = d.clip(lower=0).ewm(alpha=1 / 14, adjust=False).mean(); dn = (-d.clip(upper=0)).ewm(alpha=1 / 14, adjust=False).mean()
    F["rsi14"] = 100 - 100 / (1 + up / dn)
    F["vol_z"] = (df.volume - df.volume.rolling(288).mean()) / df.volume.rolling(288).std()
    oi = df.oi.shift(1)                                                     # OI snapshot known after the bar
    F["oi_chg_12"] = oi.pct_change(12); F["oi_chg_48"] = oi.pct_change(48)
    F["oi_z"] = (oi - oi.rolling(672, min_periods=300).mean()) / oi.rolling(672, min_periods=300).std()     # 7 days
    fs = funding.sort_index(); fz = (fs - fs.rolling(90, min_periods=30).mean()) / fs.rolling(90, min_periods=30).std()   # ~30 days of 8h
    F["funding"] = fs.reindex(idx.union(fs.index)).ffill().reindex(idx).values
    F["funding_z"] = fz.reindex(idx.union(fz.index)).ffill().reindex(idx).values
    p = df.premium
    F["premium_z"] = (p - p.rolling(288).mean()) / p.rolling(288).std()
    dc = daily_close.sort_index()
    dsma = (dc / dc.rolling(200).mean() - 1); dret7 = dc.pct_change(7)
    avail = dc.index + pd.Timedelta(days=1)                                 # known once the day has closed
    for name, s in (("d_sma200", dsma), ("d_ret7", dret7)):
        s2 = pd.Series(s.values, index=avail)
        F[name] = s2.reindex(idx.union(s2.index)).ffill().reindex(idx).values
    F["ret_48"] = c.pct_change(48); F["ret_96"] = c.pct_change(96)
    F["hour"] = idx.hour; F["dow"] = idx.dayofweek
    tb = df.taker_buy_volume.rolling(48).sum(); vv = df.volume.rolling(48).sum()
    F["fut_flow_48"] = (2 * tb - vv) / vv
    # helpers for box features
    F["delta"] = 2 * df.taker_buy_volume - df.volume
    hh = df[["high", "low", "close"]].resample("1h").agg({"high": "max", "low": "min", "close": "last"}).dropna()
    upm = hh.high.diff(); dnm = -hh.low.diff()
    pdm = pd.Series(np.where((upm > dnm) & (upm > 0), upm, 0.0), index=hh.index); ndm = pd.Series(np.where((dnm > upm) & (dnm > 0), dnm, 0.0), index=hh.index)
    trr = pd.concat([hh.high - hh.low, (hh.high - hh.close.shift()).abs(), (hh.low - hh.close.shift()).abs()], axis=1).max(axis=1).ewm(alpha=1 / 14, adjust=False).mean()
    pdi = 100 * pdm.ewm(alpha=1 / 14, adjust=False).mean() / trr; ndi = 100 * ndm.ewm(alpha=1 / 14, adjust=False).mean() / trr
    adx = (100 * (pdi - ndi).abs() / (pdi + ndi)).ewm(alpha=1 / 14, adjust=False).mean(); adx.index = adx.index + pd.Timedelta(hours=1)
    F["adx_1h"] = adx.reindex(idx.union(adx.index)).ffill().reindex(idx).values
    bbw = c.rolling(80).std() * 4 / c.rolling(80).mean()
    F["bbw_pct"] = bbw.rolling(96 * 30, min_periods=96 * 5).rank(pct=True)
    return F.replace([np.inf, -np.inf], np.nan)


def box_rows(df, F, positions, with_label=False):
    """Candidate boxes at the given bar positions (decision = close of that bar). Returns one row per (position, N)."""
    h, l, c = df.high.values, df.low.values, df.close.values; n = len(df)
    a = F.atr.values; dl = F.delta.values; v = df.volume.values
    rows = []
    for N in NS:
        Hs, Lsr = pd.Series(h), pd.Series(l)
        U = Hs.rolling(N).max().values; L = Lsr.rolling(N).min().values
        U4 = Hs.rolling(N * 4).max().values; L4 = Lsr.rolling(N * 4).min().values
        net = np.abs(pd.Series(c).diff(N).values); path = pd.Series(np.abs(np.diff(c, prepend=c[0]))).rolling(N).sum().values
        er = net / path
        tt = pd.Series(np.arange(n, dtype=float))
        cov = (tt * c).rolling(N).mean().values - tt.rolling(N).mean().values * pd.Series(c).rolling(N).mean().values
        slope = cov / ((N * N - 1) / 12.0)
        cvd_n = pd.Series(dl).rolling(N).sum().values / pd.Series(np.abs(dl)).rolling(N).sum().values
        vtr = pd.Series(v).rolling(N).mean().values / pd.Series(v).rolling(N).mean().shift(N).values
        if with_label:
            fh = pd.Series(h[::-1]).rolling(F_FWD).max().values[::-1]; fl = pd.Series(l[::-1]).rolling(F_FWD).min().values[::-1]
            fh = np.r_[fh[1:], np.nan]; fl = np.r_[fl[1:], np.nan]
        for t in positions:
            W = U[t] - L[t]
            if not np.isfinite(W) or W <= 0 or t < N: continue
            sh, sl = h[t - N + 1:t + 1], l[t - N + 1:t + 1]
            tt_, tb_ = np.sum(sh >= U[t] - 0.1 * W), np.sum(sl <= L[t] + 0.1 * W)
            r = dict(pos=t, N=N, U=U[t], L=L[t], width_pct=W / c[t], width_atr=W / a[t], pos_in_box=(c[t] - L[t]) / W,
                     touch_top=tt_, touch_bot=tb_, bars_since_high=N - 1 - np.argmax(sh), bars_since_low=N - 1 - np.argmin(sl),
                     width_vs_4N=W / (U4[t] - L4[t]) if np.isfinite(U4[t]) else np.nan, eff_ratio=er[t], slope_norm=slope[t] * N / W,
                     cvd_balance=cvd_n[t], vol_trend=vtr[t], touch_balance=min(tt_, tb_) / max(tt_ + tb_, 1))
            if with_label:
                r["holds"] = float(fh[t] <= U[t] + OVER * W and fl[t] >= L[t] - OVER * W) if np.isfinite(fh[t]) else np.nan
            rows.append(r)
    B = pd.DataFrame(rows)
    for col in ("adx_1h", "bbw_pct") + tuple(BAR_FEATS):
        B[col] = F[col].values[B.pos.values]
    B["date"] = df.index[B.pos.values]
    return B.replace([np.inf, -np.inf], np.nan)


def decision_positions(index):
    """Decide at the close of each hour = the 15m bar that opens at minute 45."""
    return np.flatnonzero(index.minute == 45)
