"""
Train the Strategy 1 (mean reversion W/M) model from the history in btc_data/parquet.
  py train_mr.py                      -> walk-forward check 2021-2026, then trains on everything and writes mr_model.txt / mr_model.json
Does not touch breakout_model.joblib or the range models.
"""
import json, sys
from pathlib import Path
import numpy as np, pandas as pd, lightgbm as lgb
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import mr_lib as M

P = Path.home() / "btc_data" / "parquet"
PRE = {"BTC": "", "ETH": "ETHUSDT_", "SOL": "SOLUSDT_"}
PARAMS = dict(objective="huber", alpha=1.5, learning_rate=0.03, num_leaves=15, min_child_samples=300, feature_fraction=0.7,
              bagging_fraction=0.8, bagging_freq=1, lambda_l2=10, verbose=-1, seed=7)
ROUNDS = 300


def load(coin):
    p = PRE[coin]
    m = pd.read_parquet(P / f"{p}futures_klines_1m.parquet", columns=["date", "open", "high", "low", "close", "volume", "taker_buy_volume"])
    m = m.drop_duplicates("date").set_index("date").sort_index()
    b = m.resample("15min").agg({"open": "first", "high": "max", "low": "min", "close": "last", "volume": "sum", "taker_buy_volume": "sum"}).dropna()
    fr = pd.read_parquet(P / f"{p}funding_rate.parquet", columns=["date", "last_funding_rate"]).drop_duplicates("date").set_index("date").sort_index()
    b["funding"] = fr.last_funding_rate.reindex(b.index, method="ffill")
    mt = pd.read_parquet(P / f"{p}metrics.parquet", columns=["date", "sum_open_interest_value"]).drop_duplicates("date").set_index("date").sort_index()
    b["oi"] = mt.sum_open_interest_value.reindex(b.index, method="ffill", tolerance=pd.Timedelta("1h"))
    return b


def build():
    out = []
    for coin in PRE:
        b = load(coin)
        ev, _ = M.detect(b, coin)
        E = pd.DataFrame(ev); n = len(b)
        E = E[E.e <= n - 1 - M.HOLD_BARS].copy()
        E["gross"] = [M.hold72(b, r.e, r.side, r.stop) for r in E.itertuples()]
        E = E.dropna(subset=["gross"])
        E["net"] = E.gross - M.COST * 100 / E.R_pct
        out.append(E); print(f"{coin}: {len(E)} setups ({b.index[0].date()} -> {b.index[-1].date()})")
    return pd.concat(ignore_index=True, objs=out).sort_values("t").reset_index(drop=True)


def fit(tr):
    m = lgb.train(PARAMS, lgb.Dataset(tr[M.FEATS].astype(float), tr.net.clip(-3, 15)), ROUNDS)
    return m, float(np.quantile(m.predict(tr[M.FEATS].astype(float)), 0.8))


def one_per_coin(D):
    keep, busy = [], {}
    for i, r in D.sort_values("t").iterrows():
        if r.coin in busy and r.t < busy[r.coin]: continue
        keep.append(i); busy[r.coin] = r.t + pd.Timedelta("72h")
    return D.loc[keep]


def main():
    ev = build()
    # walk-forward check: model for year Y trained only on setups entered before Y
    ev["score"] = np.nan; ev["thr"] = np.nan
    for Y in range(2021, ev.t.dt.year.max() + 1):
        tr = ev[ev.t < pd.Timestamp(f"{Y}-01-01", tz="UTC") - pd.Timedelta("4D")]; te = ev.t.dt.year == Y
        m, thr = fit(tr); ev.loc[te, "score"] = m.predict(ev.loc[te, M.FEATS].astype(float)); ev.loc[te, "thr"] = thr
    S = one_per_coin(ev[ev.score.notna() & ev.at_level & (ev.kind == "confirmed") & (ev.score >= ev.thr)])
    w, ls = S.net[S.net > 0], S.net[S.net <= 0]
    eq = S.net.cumsum(); dd = float((eq - eq.cummax()).min())
    stats = dict(trades=int(len(S)), per_year=round(len(S) / S.t.dt.year.nunique(), 1), profit_factor=round(w.sum() / -ls.sum(), 2),
                 win_rate=round(len(w) / len(S), 3), avg_win_R=round(w.mean(), 2), avg_loss_R=round(ls.mean(), 2),
                 expectancy_R=round(S.net.mean(), 3), max_drawdown_R=round(dd, 1),
                 by_year={int(y): round(float(g.net.sum()), 1) for y, g in S.groupby(S.t.dt.year)})
    print("walk-forward 2021+ (confirmed entries at a level, one trade per coin, 0.1% costs):", json.dumps(stats))
    # final model on everything
    m, thr = fit(ev)
    m.save_model(str(HERE / "mr_model.txt"))
    json.dump({"features": M.FEATS, "thr": thr, "trained_rows": int(len(ev)), "trained_to": str(ev.t.max()), "params": PARAMS,
               "rounds": ROUNDS, "walk_forward": stats}, open(HERE / "mr_model.json", "w"), indent=1)
    print(f"saved mr_model.txt / mr_model.json  (threshold {thr:.4f}, trained on {len(ev)} setups to {ev.t.max():%Y-%m-%d})")
    ev.to_parquet(HERE / "mr_training_setups.parquet")
    import backtest_rules                     # re-compute the live-rules backtest (12h time stop + Fear & Greed gate) for the dashboard
    backtest_rules.main()


if __name__ == "__main__":
    main()
