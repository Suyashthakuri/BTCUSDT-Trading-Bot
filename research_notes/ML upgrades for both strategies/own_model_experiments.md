# Own walk-forward model experiments (run 10 Dec 2026 on the trader's data)

These are first-hand backtests on the trader's own data, not literature. They are the primary evidence for the report.
Nothing live was changed: `breakout_model.joblib` and `mr_model.txt` are untouched. Scripts and outputs are in the session scratchpad (s2_ml.py, s2_blend.py, s1_ml.py).

## Protocol

- Data: Binance BTC/ETH/SOL perpetual futures, events from 2021 to 6 Dec 2026.
- Strategy 2 (breakout): about 16,000 breakout events with outcomes simulated under the desk rules (1.5 ATR stop, 5 ATR trailing stop, 72h max, fees). Every candidate model is refit every 6 months using only events that had finished before the period. The per-coin threshold is a quantile of that coin's scores in the previous 6-month period (out-of-sample scores). One trade per coin at a time. Trading window Jul 2021 to Nov 2026.
- Strategy 1 (W/M mean reversion): all candidates judged under the live rules (Fear & Greed gate, 12h time stop, 72h max, coin freed on exit, 0.1% cost, confirmed at-level setups only). Refit yearly with a 4-day gap; threshold from the previous year's out-of-sample scores; trading window 2022 to 2026.
- Dev period = up to end 2024; holdout = 2025-2026. A candidate counts as better only if it wins on dev AND holdout, across thresholds, and across random seeds.
- R = profit in units of the initial risk. PF = profit factor (gross wins / gross losses).
- Number of model variants tried in this round: about 14 for Strategy 2, 13 for Strategy 1 (27 total, plus 4 thresholds). This matters for the multiple-testing caveat.

## Strategy 2 results (threshold quantile 0.93 = live trade frequency, about 2.3 trades a week)

| Model | Trades | PF | Win | Exp R | Total R | Max DD (R) | PF without top 10 | Dev PF | Holdout PF |
|---|---|---|---|---|---|---|---|---|---|
| Baseline: live recipe (5 ExtraTrees + RandomForest classifiers, P(R>0)) | 657 | 1.84 | 32% | +0.56 | +370 | -36 | 1.40 | 1.65 | 2.14 |
| LightGBM classifier P(R>0) | 700 | 1.75 | 32% | +0.50 | +353 | -37 | 1.34 | 1.61 | 1.93 |
| LightGBM regressor (huber on R) | 511 | 1.84 | 32% | +0.56 | +284 | -38 | 1.27 | 1.63 | 2.10 |
| LightGBM classifier P(R>1) | 637 | 1.61 | 30% | +0.43 | +275 | -31 | 1.22 | 1.43 | 1.85 |
| HistGradientBoosting classifier | 673 | 1.43 | 28% | +0.31 | +207 | -53 | 1.08 | 1.44 | 1.42 |
| **ExtraTrees regressor on R (clipped -1.5..10)** | 653 | **1.98** | 31% | +0.68 | +446 | -36 | 1.52 | 1.59 | 2.69 |
| LightGBM classifier + 13 extra features | 650 | 1.76 | 31% | +0.51 | +331 | -48 | 1.32 | 1.66 | 1.91 |
| LightGBM regressor + extra features | 489 | 1.74 | 31% | +0.50 | +242 | -41 | 1.14 | 1.47 | 2.12 |
| Live recipe + extra features | 661 | 1.84 | 32% | +0.55 | +366 | -37 | 1.39 | 1.72 | 2.04 |
| ExtraTrees regressor + extra features | 633 | 1.90 | 29% | +0.63 | +400 | -45 | 1.42 | 1.64 | 2.30 |

Extra features tested (all causal): BTC context (24h/4d/12d return, distance from 240h EMA, volatility ratio, range position), coin id, Fear & Greed, breadth of same-direction breakouts in other coins in the last 6h, counts of recent same-side and opposite-side breakouts on the same coin, result of the last breakout. **They added nothing**: every model with extra features was equal to or worse than the same model without them.

Gradient boosting (LightGBM, HistGradientBoosting) was equal to or worse than the bagged-tree baseline in every form. Changing the label to "big winner" (R>1) was worse.

### Robustness of the one winner (ExtraTrees regressor on R)

PF by threshold quantile, fully causal selection; A and B are two independent seed sets:

| Threshold quantile | Trades (baseline) | Baseline PF | ET regressor A | ET regressor B | Blend baseline + ET regressor (A / B) |
|---|---|---|---|---|---|
| 0.85 | 1,164 | 1.62 | 1.61 | 1.62 | 1.60 / 1.57 |
| 0.90 | 878 | 1.67 | 1.88 | 1.85 | 1.82 / 1.78 |
| 0.93 | 645 | 1.84 | 2.01 | 1.97 | 1.78 / 1.82 |
| 0.95 | 504 | 1.81 | 2.10 | 1.95 | 1.94 / 1.94 |

- Total R at q0.93: baseline +365R, ET regressor +450R / +436R, with the same number of trades and the same max drawdown (about -36R).
- By coin at q0.93: BTC 2.29 -> 2.39, ETH 2.16 -> 2.17, SOL 1.30 -> 1.66. Most of the gain is on SOL.
- Dev vs holdout at q0.93: dev PF 1.66 baseline vs 1.58 / 1.53 for the ET regressor (slightly WORSE); holdout PF 2.14 vs 2.80 / 2.79 (much better). At q0.90 and q0.95 (seed A) dev PF is slightly better (1.65 vs 1.60; 1.71 vs 1.65). So the gain comes almost entirely from 2025-2026.
- PF without the 10 best trades: 1.40 baseline vs 1.50-1.53.
- Month-block bootstrap of the PF gain over baseline (4,000 resamples): q0.90 median +0.20, 90% range -0.03 to +0.47, 93% chance the gain is above zero; q0.93 median +0.17, 90% range -0.06 to +0.41, 89% chance above zero. Not significant at the usual 95% level.
- Bootstrap 90% range of the baseline's own PF at q0.93: 1.43 to 2.39. The uncertainty of any PF figure here is about +/-0.4, larger than every model difference measured.
- A blend that looked best in the first pass (PF 2.07) used ranks computed inside the test period. Redone causally it showed no gain at q0.93 (PF 1.78-1.82) and a gain only at q0.90 and q0.95. Treated as not robust.
- A three-model blend (baseline + ET regressor + LightGBM classifier) gave PF 1.73 / 1.87 / 1.84 / 1.95 at q 0.85 / 0.90 / 0.93 / 0.95: no consistent gain over the ET regressor alone.
- Requiring both models to agree: PF 1.68 / 1.76 / 1.79 / 1.91: no consistent gain.

### Reading

- The live Strategy 2 recipe is already close to the best that these model families get from this data.
- The only candidate with a repeatable edge is an ExtraTrees regressor that predicts R instead of win/lose: PF about +0.15 to +0.2 at the live trade frequency, stable across seeds and across thresholds of 0.90 and above, no gain at 0.85. The gain is concentrated in the holdout years and in SOL and is about 90% likely to be real by bootstrap, so it is suggestive, not proven. With 27 variants tried, one variant showing a gain of this size by chance is plausible.
- Trade frequency is a bigger and more certain lever than the model: the baseline's PF is 1.62 at the top 15% of signals, 1.67 at the top 10%, 1.84 at the top 7%, 1.81 at the top 5%. Tightening past the live setting does not help.

## Strategy 1 results (live rules, 2022-2026)

PF at three selectivity levels (share of confirmed at-level setups taken). Trades in brackets.

| Model | Top 50% | Top 30% | Top 15% | Holdout PF (50% / 30% / 15%) |
|---|---|---|---|---|
| Current model (LightGBM huber on 72h-hold R, all setups) | 1.34 (787) | 1.29 (530) | 1.37 (281) | 1.16 / 1.07 / 1.28 |
| Same, trained on the live-rule outcome (12h time stop) | 1.34 (797) | 1.22 (538) | 1.32 (282) | 1.26 / 1.03 / 1.13 |
| Live-rule label + positioning features (long/short ratios, taker flow) | **1.43** (776) | **1.44** (494) | 1.41 (232) | 1.17 / 1.26 / 1.28 |
| Live-rule label, trained on confirmed setups only | 1.32 | 1.16 | 1.09 | 1.30 / 0.96 / 0.94 |
| Live-rule label, trained on confirmed at-level setups only | 1.30 | 1.45 | 1.55 | 1.20 / 1.30 / 1.19 |
| LightGBM classifier P(win) | 1.34 | 1.26 | 1.14 | 1.30 / 0.89 / 0.84 |
| LightGBM classifier P(R>1) | 1.35 | 1.20 | 1.25 | 1.35 / 1.03 / 0.97 |
| ExtraTrees + RandomForest classifier (Strategy 2 recipe) | 1.37 | 1.21 | 1.21 | 1.28 / 1.07 / 0.90 |
| ExtraTrees regressor | 1.23 | 1.31 | 1.44 | 1.25 / 1.43 / 1.59 |
| ExtraTrees regressor + positioning | 1.17 | 1.30 | 1.24 | 1.16 / 1.23 / 1.11 |
| Blends (3 kinds) | 1.23-1.41 | 1.26-1.40 | 1.21-1.33 | 0.93-1.30 |

Other figures:
- Total R, top 50%: current model +154R (max DD -34R); with positioning features +186R (max DD -25R). Top 30%: +80R vs +111R. Top 15%: +48R vs +44R.
- PF without the 10 best trades is 0.9 to 1.2 for every Strategy 1 model: the edge depends on a small number of big winners.
- No model has a holdout PF above 1.6; most are 0.9 to 1.3.
- Rankings flip between selectivity levels (for example the ExtraTrees regressor is worst at 50% and best on holdout at 15%), which is the signature of noise.
- Earlier in this project the same model retrained with different seeds moved PF by about +/-0.03, and month-level sampling noise is far larger.

### Reading

- No alternative model reliably beats the current Strategy 1 model. Every difference is inside the noise.
- The only variant that is equal or better at all three selectivity levels and on both dev and holdout is "live-rule label + positioning features" (PF about 1.43 vs 1.34 at 50%, 1.44 vs 1.29 at 30%). The size of the gain (+0.1 PF) is small against the noise, and positioning data starts Dec 2021 for ETH/SOL. This agrees with the earlier finding that the top-trader long/short ratio is a useful contrarian input for this strategy.
- Being more selective does NOT raise Strategy 1's PF: 1.34 at the top 50%, 1.29 at 30%, 1.37 at 15%. Taking the top 50% instead of fewer trades roughly doubles total R (+154R vs +80R at 30%) at a similar PF, with a deeper drawdown (-34R vs -17R). The model's ranking power is weak; most of Strategy 1's edge comes from the setup rules, the Fear & Greed gate and the 12h time stop, not from the ML score.
- Strategy 1 remains the weaker strategy: PF 1.3 to 1.45 against Strategy 2's 1.8 to 2.0.

## Earlier results from this project that bear on the question

- Strategy 1 rule changes already adopted raised its PF more than any model change tested here: 12h time stop (PF 1.10 -> 1.16), Fear & Greed gate (-> about 1.26), both under the live rules -> 1.27 on 990 trades. A further positioning filter (top-trader account long/short ratio z-score, contrarian) gave about 1.41 with half the trades; it is currently a paper-trade flag.
- Adding Fear & Greed or funding as ML features to Strategy 1 hurt; funding-rate filters gave no benefit.
- Strategy 2 without its 10 best trades has PF about 1.40; three trades in August 2026 (+35R, +28R, +24R) dominate its total.
- Monthly correlation between the two strategies is 0.22.

## Caveats

- 27 model variants and 4 thresholds were tried on the same history. Bailey et al.'s warning about backtest overfitting applies: the best of many variants is biased upward.
- PF confidence ranges are wide (about +/-0.4 for Strategy 2 at 650 trades).
- Outcomes use 1h/15m bar simulation with fixed cost assumptions; slippage on breakout bars may be worse live.
- SOL and ETH positioning data starts Dec 2021.
- Ideas from the literature notes that were NOT tested in this round: taker imbalance x signed return on the trigger bar, hour-of-week in New York time, minutes to funding, multi-day Donchian (10-50 day) agreement flags, a veto on mean-reversion longs when the swept low is also a multi-week low, Amihud illiquidity and realized semivariance / jump share, probability-based position sizing, combinatorial purged cross-validation.

## Rule refinement round (10 Dec 2026, after the model experiments)

Models unchanged (live recipes, walk-forward scores). Only rules were changed: filters and exits. Nothing live was changed.
Scripts in the session scratchpad: s2_rules.py, s2_refine.py, s2_final.py, s2_pick.py, s1_rules.py, s1_refine.py, s1_final.py, refined_equity.py.

Method: bucket study to find candidate filters; one-at-a-time threshold sweeps to pick values on a plateau, not a peak; dev (to 2024) vs holdout (2025-26);
month-block bootstrap of the profit-factor (PF) gain; nested walk-forward where the rule thresholds are re-chosen from past trades only.

### Strategy 1 (W/M mean reversion), confirmed at-level setups 2021-2026, live exit unchanged (12h check, 72h max)

| Version | Trades | Per week | PF | PF 2021-24 | PF 2025-26 | Total R | Max DD |
|---|---|---|---|---|---|---|---|
| Live (model threshold, Fear & Greed 25/75) | 989 | 3.2 | 1.29 | 1.34 | 1.18 | +167 | -41R |
| Recommended: live model + positioning z < 0.5 + W depth > 2.5 ATR + Fear & Greed 35/65 | 426 | 1.4 | 1.95 | 2.00 | 1.86 | +205 | -12R |
| Strictest: recommended + ATR regime < 1.2 + Fear & Greed 7-day change > -7 | 283 | 0.9 | 2.16 | 2.14 | 2.21 | +170 | -7R |

- Positioning z = z-score of the log top-trader account long/short ratio vs its last 30 days, side-aligned; skip when >= 0.5 (crowded on the trade's side). Missing data passes (ETH/SOL before Dec 2021).
- Plateaus: positioning cut 0.25-0.6 gives PF 1.88-1.95; depth 2.25-3.0 gives 1.85-1.95; Fear & Greed 30-45 gives 1.95-2.00; model threshold offset -0.1 to +0.2 gives 1.79-1.95.
- The 20-day range-position rule from the first pass added nothing once the other filters were in (PF 1.83 without it vs 1.81 with it) and was dropped.
- Recommended version: every year profitable (PF by year 2.29, 1.80, 2.48, 1.38, 1.81, 1.95); BTC 2.00, ETH 1.77, SOL 2.10; shorts 1.82, longs 2.11.
- Bootstrap, recommended vs live: PF gain median +0.66, 90% range +0.41 to +0.96, P(gain > 0) about 100% (holdout 99%).
- Nested walk-forward, out-of-sample 2023-26: PF 1.83 (first grid) and 2.62 (second grid, 145 trades) vs live 1.34 in the same window.
- Exits: 39 variants on the filtered set. 12h check is on a plateau (8h to 24h give 1.79-1.92). Shorter checks, targets, breakeven, trailing and wider stops were all worse or equal.

### Strategy 2 (breakout), Jul 2021-Nov 2026

| Version | Trades | Per week | PF | PF 2021-24 | PF 2025-26 | Total R | Max DD |
|---|---|---|---|---|---|---|---|
| Live (top 7% of signals, no filters, 1.5 ATR stop, 5 ATR trail, 72h) | 664 | 2.3 | 1.84 | 1.66 | 2.14 | +376 | -36R |
| Recommended: top 15% of signals + trend + volatility + Fear & Greed 35/65 filters + 24h check | 509 | 1.8 | 2.39 | 2.16 | 2.71 | +442 | -15R |
| Same at top 20% of signals | 644 | 2.3 | 2.28 | 2.04 | 2.65 | +523 | -16R |
| Strictest: recommended + 24h range < 4.77 ATR + 8 ATR trail and 7-day max hold | 387 | 1.4 | 2.71 | 2.48 | 3.04 | +454 | -18R |

- Trend filter: skip if the 30-day return is against the trade by more than 10% (cuts from -20% to 0% give PF 2.09-2.25; consistent in 2021-24).
- Volatility filter: skip if hourly ATR% is at or above 1.2 times its own 90-day median (coin-neutral; monotone: 1.5 -> 2.01, 1.35 -> 2.09, 1.2 -> 2.20, 1.1 -> 2.38). The gain is larger in 2025-26 than in 2021-24.
- Fear & Greed gate: no longs below 35, no shorts above 65 (25 -> PF 2.20, 35 -> 2.39, 40 similar, 45 worse).
- 24h check: close if below +0.5R after 24 hours (adds about +0.1 PF; plateau 18-24h, 0.5-1.0R).
- Recommended version: every year profitable (PF by year 2.48, 1.52, 2.32, 2.29, 2.33, 3.33); BTC 1.91, ETH 3.30, SOL 2.18.
- Bootstrap, recommended vs live: PF gain median +0.54, 90% range +0.16 to +0.94, P(gain > 0) 98.9% (2021-24: 92.7%; 2025-26: 96.3%).
- Nested walk-forward, out-of-sample 2023-26: PF 2.20 (first grid) and 2.65 (second grid) vs live 2.05 in the same window.
- Exits: about 100 variants. Live stop and trail stay near the best. Wider trails (8-12 ATR) with longer holds raise total R and PF in 2025-26 but deepen drawdown and add nothing in 2021-24 unless combined with the range-width filter.
- Not adopted: breakeven stops, profit targets, tighter trails, coin exclusion, long-only, big-level-only (halves trades, no gain in 2021-24), break-strength filter (inconsistent in the unfiltered data), the ExtraTrees-regressor score (PF 1.88 vs 2.10 with the same filters).

### Both strategies together (Jul 2021-Nov 2026; Strategy 1 at 0.25% risk, Strategy 2 at 1% risk split by same-direction open trades)

| | Live | Recommended | Strictest |
|---|---|---|---|
| Trades a week | 5.5 | 3.1 | 2.3 |
| Profit factor | 1.56 | 2.22 | 2.50 |
| Average month | +5.0% | +5.8% | +5.7% |
| Median month | +3.4% | +3.3% | +1.9% |
| Worst month | -14.6% | -8.3% | -8.2% |
| Max drawdown | -23.6% | -12.9% | -10.7% |
| $10,000 becomes | $207k | $340k | $300k |

Chart: reports/equity_curve_refined.png.

Caveats: the rules were chosen on the same history (about 250 rule variants per strategy were looked at); a cluster of large winners in August 2026 lifts every version;
funding payments are not modelled; positioning data starts Dec 2021 for ETH and SOL.
