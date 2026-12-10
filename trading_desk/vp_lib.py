"""
Volume-profile value areas for the two value-area rules (added 10 Dec 2026). The live desk (desk.py) and the Strategy 1 backtest
(backtest_rules.py) both use this file, so they compute the same numbers.

Method (the same as the dashboard's volume profile): each bar's volume is spread over the price rows its high-low range covers, in
proportion to the overlap (a bar with high == low puts all of it in its own row). POC = the busiest row (the lowest one if tied).
The value area grows from the POC, adding whichever neighbouring row is busier (the upper one on a tie), until it holds 70% of the
volume. VAL = bottom of its lowest row, VAH = top of its highest row. Days are UTC days.

  day_va(...)    one UTC day on 24 rows. Strategy 2 uses YESTERDAY's: a breakout is taken only once price is outside it
                 (a long above its VAH, a short below its VAL).
  week_va(...)   the 7 UTC days ending with a given day: each day profiled on 200 rows, then merged onto 120 rows over the 7 days'
                 combined range. Strategy 1 uses the 7 days ending YESTERDAY: it skips a long above that VAH and a short below that VAL.

A day with less than 90% of its bars counts as missing; then the value area is None and the rule is off.
"""
import numpy as np

DAY_S = 86400
ROWS_DAY, ROWS_FINE, ROWS_WEEK = 24, 200, 120
VA_SHARE = 0.70
MIN_COVER = 0.9


def profile(h, l, v, lo, hi, n):
    """Volume per row for bars (h, l, v) over [lo, hi] split into n equal rows."""
    st = (hi - lo) / n; e = lo + st * np.arange(n + 1); out = np.zeros(n); flat = h <= l
    if flat.any():
        np.add.at(out, np.clip(np.floor((l[flat] - lo) / st), 0, n - 1).astype(int), v[flat])
    k = ~flat
    if k.any():
        hk, lk, vk = h[k], l[k], v[k]
        f = np.clip(np.minimum(hk[:, None], e[None, 1:]) - np.maximum(lk[:, None], e[None, :-1]), 0, None) / (hk - lk)[:, None]
        out += (vk[:, None] * f).sum(0)
    return out


def value_area(vol, lo, hi, share=VA_SHARE):
    """(VAL, POC, VAH) of a profile whose n rows split [lo, hi] equally."""
    n = len(vol); st = (hi - lo) / n; poc = int(np.argmax(vol)); tot = vol.sum(); u = d = poc; acc = vol[poc]
    while acc < share * tot:
        up = vol[u + 1] if u < n - 1 else -1; dn = vol[d - 1] if d > 0 else -1
        if up < 0 and dn < 0: break
        if up >= dn: u += 1; acc += up
        else: d -= 1; acc += dn
    return lo + d * st, lo + (poc + .5) * st, lo + (u + 1) * st


def _day(t, h, l, v, day, bar_s):
    """The bars of UTC day `day` (days since 1970-01-01), or None if the day is incomplete. t = bar open times in seconds, sorted."""
    s = np.searchsorted(t, day * DAY_S); e = np.searchsorted(t, (day + 1) * DAY_S)
    if e - s < MIN_COVER * DAY_S / bar_s: return None
    hh, ll, vv = h[s:e], l[s:e], v[s:e]; lo, hi = float(ll.min()), float(hh.max())
    if hi <= lo or vv.sum() <= 0: return None
    return hh, ll, vv, lo, hi


def day_va(t, h, l, v, day, bar_s=60, rows=ROWS_DAY):
    """Value area (VAL, POC, VAH) of one UTC day, or None."""
    x = _day(t, h, l, v, day, bar_s)
    if x is None: return None
    hh, ll, vv, lo, hi = x
    return value_area(profile(hh, ll, vv, lo, hi, rows), lo, hi)


def week_va(t, h, l, v, last_day, days=7, bar_s=60, cache=None):
    """Value area (VAL, POC, VAH) of the `days` UTC days ending with last_day, or None if any of them is missing.
    cache: optional dict that keeps each day's 200-row profile between calls (backtests)."""
    parts = []
    for d in range(last_day - days + 1, last_day + 1):
        if cache is not None and d in cache: parts.append(cache[d]); continue
        x = _day(t, h, l, v, d, bar_s)
        p = None if x is None else (x[3], x[4], profile(x[0], x[1], x[2], x[3], x[4], ROWS_FINE))
        if cache is not None: cache[d] = p
        parts.append(p)
    if any(p is None for p in parts): return None
    L0 = min(p[0] for p in parts); H0 = max(p[1] for p in parts)
    edges = np.linspace(L0, H0, ROWS_WEEK + 1); vol = np.zeros(ROWS_WEEK)
    for lo, hi, fp in parts:
        stp = (hi - lo) / ROWS_FINE
        vol += np.histogram(lo + stp * (np.arange(ROWS_FINE) + .5), bins=edges, weights=fp)[0]
    return value_area(vol, L0, H0)


def position(price, side, va):
    """Where price sits in a value area from the trade's side: 0 = near edge (VAL for a long, VAH for a short), 1 = far edge,
    below 0 = outside on the near side, above 1 = beyond the far edge."""
    VAL, POC, VAH = va
    return ((price - VAL) if side == 1 else (VAH - price)) / (VAH - VAL)
