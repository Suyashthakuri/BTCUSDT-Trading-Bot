# Model upgrades barely beat the noise

Twenty-seven new model variants were tested walk-forward on your own data, and none beat your live models by a margin you can trust. The live recipes are already close to the best these methods get from this data. Each strategy produced one candidate worth paper-trading beside the live model. For Strategy 2 (breakouts) it is a model that predicts how many R a trade will make instead of whether it wins: profit factor rose from about 1.84 to about 1.98 at the live trade frequency, with the same trade count and drawdown. For Strategy 1 (W/M mean reversion) it is the current model retrained on the live 12h-time-stop outcome with positioning features added: profit factor rose from about 1.34 to 1.43. Both gains are smaller than the uncertainty in the measurement, which is about ±0.4 profit factor for Strategy 2, and the Strategy 2 gain comes almost entirely from 2025-2026 and from SOL. Gradient boosting, "big winner" labels, model blends and 13 extra features all failed to help. The published research agrees with this picture: it supports the model family you already use and promises only small gains from this kind of filtering. Nothing here justifies touching `breakout_model.joblib` or `mr_model.txt`; the two candidates are for paper trading only.

Four terms are used throughout. **Profit factor (PF)** is gross winnings divided by gross losses, so 1.0 is break-even. **R** is profit measured in units of the trade's initial risk, so a trade stopped out at the initial stop loses 1R. A **walk-forward test** retrains the model at intervals using only trades that had already finished, then scores it on the period that follows, as it would have run live. **Overfitting** means a result that fits the quirks of past data and does not repeat. The more variants you try, the more likely the best one won by luck.

## Strategy 2: predicting R instead of win/lose is the only candidate, worth about +0.15 PF

The test covered about 16,000 breakout events from 2021 to 6 December 2026 under the desk rules (1.5 ATR stop, 5 ATR trailing stop, 72h maximum, fees). Every model was refit every six months, and each coin's entry threshold came from the previous period's scores. A candidate counted as better only if it won in the development period (to end 2024) and the holdout period (2025-2026, kept aside for checking), across thresholds and across random seeds ([own experiments](../research_notes/ML%20upgrades%20for%20both%20strategies/own_model_experiments.md)).

| Model (top 7% of signals, about 2.3 trades a week) | Trades | PF | Total R | PF without 10 best trades | PF to 2024 | PF 2025-26 |
|---|---|---|---|---|---|---|
| Live recipe (ExtraTrees + RandomForest, predicts win/lose) | 657 | 1.84 | +370 | 1.40 | 1.65 | 2.14 |
| **ExtraTrees regressor (predicts R, clipped at -1.5 and +10)** | 653 | **1.98** | +446 | 1.52 | 1.59 | 2.69 |
| LightGBM, predicts win/lose | 700 | 1.75 | +353 | 1.34 | 1.61 | 1.93 |
| LightGBM, predicts R | 511 | 1.84 | +284 | 1.27 | 1.63 | 2.10 |
| LightGBM, predicts "big winner" (R above 1) | 637 | 1.61 | +275 | 1.22 | 1.43 | 1.85 |
| HistGradientBoosting, predicts win/lose | 673 | 1.43 | +207 | 1.08 | 1.44 | 1.42 |
| Live recipe + 13 extra features | 661 | 1.84 | +366 | 1.39 | 1.72 | 2.04 |

**Gradient boosting was equal to or worse than your bagged-tree recipe in every form**, and relabelling the target as "big winner" made it worse. The 13 extra features added nothing: BTC context, coin identity, Fear & Greed, breadth of breakouts across coins, counts of recent breakouts and the result of the last breakout. Every model with them was equal to or worse than the same model without them.

The one winner is the same family of trees you already run, asked a different question. Strategy 2 wins only 32% of the time and lives on a few very large trades, so "will this trade end in profit" is only loosely tied to what drives profit factor. Asking "how many R will it make" lets the model rank the large winners higher. Three checks support the result. It repeated across two independent seed sets (PF 2.01 and 1.97 against 1.84). It held at tighter thresholds (2.10 and 1.95 against 1.81 at the top 5%; 1.88 and 1.85 against 1.67 at the top 10%). And it survived removing the ten best trades (1.50-1.53 against 1.40).

Three checks count against it. **In the development years it was slightly worse than the live recipe (PF 1.58 and 1.53 against 1.66 at the live threshold); the whole gain comes from 2025-2026 (2.80 against 2.14).** Most of the gain is on SOL (1.30 to 1.66), with BTC and ETH nearly unchanged. And at the looser top-15% threshold there is no gain at all (1.61 against 1.62).

Blends did not help. A blend of the live recipe and the regressor first showed PF 2.07, but that pass ranked scores using information from inside the test period. Redone correctly, it showed no gain at the live threshold (1.78-1.82). A three-model blend and a rule requiring both models to agree gave no consistent gain either.

Trade frequency is a bigger and more certain lever than the model. The live recipe's PF is 1.62 at the top 15% of signals, 1.67 at the top 10%, 1.84 at the top 7% and 1.81 at the top 5%. Your live setting already sits at the best point, and tightening further does not help.

## Strategy 1: no model reliably beats the current one, and being pickier does not help

All Strategy 1 candidates were judged under the live rules: Fear & Greed gate, 12h time stop, 72h maximum, coin freed on exit, 0.1% cost, confirmed at-level setups only. Models were refit yearly and traded 2022-2026 ([own experiments](../research_notes/ML%20upgrades%20for%20both%20strategies/own_model_experiments.md)).

| Model | PF, top 50% of setups | PF, top 30% | PF, top 15% | PF 2025-26 (50% / 30% / 15%) |
|---|---|---|---|---|
| Current model (LightGBM, predicts 72h-hold R) | 1.34 | 1.29 | 1.37 | 1.16 / 1.07 / 1.28 |
| Same, trained on the live 12h-time-stop outcome | 1.34 | 1.22 | 1.32 | 1.26 / 1.03 / 1.13 |
| **Live-rule outcome + positioning features** | **1.43** | **1.44** | 1.41 | 1.17 / 1.26 / 1.28 |
| LightGBM, predicts win/lose | 1.34 | 1.26 | 1.14 | 1.30 / 0.89 / 0.84 |
| Strategy 2 recipe (ExtraTrees + RandomForest) | 1.37 | 1.21 | 1.21 | 1.28 / 1.07 / 0.90 |
| ExtraTrees regressor | 1.23 | 1.31 | 1.44 | 1.25 / 1.43 / 1.59 |
| Blends (3 kinds) | 1.23-1.41 | 1.26-1.40 | 1.21-1.33 | 0.93-1.30 |

Every difference in this table is inside the noise. Rankings flip from one column to the next: the ExtraTrees regressor is the worst model at the top 50% and the best in the holdout at the top 15%. That pattern is what random variation looks like. No model has a holdout PF above 1.6, and most sit between 0.9 and 1.3.

**The only variant that is equal or better at all three selectivity levels, in both development and holdout, adds positioning features** (long/short ratios and taker flow) to a model trained on the live-rule outcome. At the top 50% it made +186R with a -25R maximum drawdown, against +154R and -34R for the current model. The gain of about +0.1 PF is small against the noise, and positioning data for ETH and SOL only starts in December 2021. It does agree with the earlier finding in this project that setups do worse when Binance top-trader accounts lean the same way as the trade ([own backtests](../research_notes/Crypto%20sentiment%20signals%20and%20exits/own_backtests.md)).

The model's ranking power is weak. PF is 1.34 when you take the top 50% of setups, 1.29 at the top 30% and 1.37 at the top 15%. **Taking the top 50% roughly doubles total R (+154R against +80R at the top 30%) at a similar PF, with a deeper drawdown (-34R against -17R).** Most of Strategy 1's edge comes from the setup rules, the Fear & Greed gate and the 12h time stop, not from the model score. The rule changes already adopted did more than any model tested here: they took PF from 1.10 to about 1.27 on 990 trades.

Strategy 1 remains the weaker strategy, with PF of 1.3 to 1.45 against 1.8 to 2.0 for Strategy 2. Without its ten best trades, every Strategy 1 model has a PF of 0.9 to 1.2, so the edge depends on a handful of big winners.

## The published research backs your model family and promises small gains

The literature rarely measures profit factor and never tests your exact setups, so treat it as background. Several of the findings below were read only as abstracts or search summaries.

**On models, the research supports what you already run.** On datasets of about 10,000 rows, tree-based models remain the state of the art against neural networks, which struggle with uninformative features ([Grinsztajn et al.](https://arxiv.org/abs/2207.08815)). A study of machine learning on crypto returns found that extra model complexity adds little, and that the gains depend on extreme returns in small, illiquid coins ([Cakici et al.](https://doi.org/10.1016/j.irfa.2024.103244)). That is a warning against expecting published crypto results to carry over to BTC, ETH and SOL.

On filtering trades with a second model, which is what both of your strategies do, the measured gains are modest. One study on S&P 500 futures raised the share of correct signals from 0.48 to 0.54 for a trend strategy and from 0.17 to 0.20 for a mean-reversion strategy, and its authors called the evidence limited ([Singh & Joubert](https://hudsonthames.org/does-meta-labeling-add-to-signal-efficacy/)). No study was found that compares "predict win/lose" with "predict R" for skewed trades. Your own test is the only evidence on that question.

One idea from the literature remains untested on your data. Models trained to rank candidates directly beat models that predict a value and then sort: a ranking model reached a Sharpe ratio of 2.16 against 0.27 for a regression network on US stocks, before trading costs ([Poh et al.](https://ar5iv.labs.arxiv.org/html/2012.07149)). Your decision rule is "take the top 7%", so the idea fits. The transfer from large stock cross-sections to your event data is not guaranteed.

**On features, the research explains why the extra ones failed.** At hourly horizons, traders "can barely exploit" the Bitcoin-Ethereum relationship ([Sifat et al.](https://econpapers.repec.org/RePEc:eee:riibaf:v:50:y:2019:i:c:p:306-321)), which matches the BTC-context features adding nothing. No peer-reviewed study was found that tests funding, open interest or long/short ratios as return predictors, and one paper reports that large exchanges misquote open interest ([arXiv 2310.14973](https://arxiv.org/pdf/2310.14973)).

Four published patterns were not tested in this round and are the most defensible next features.

- **Fresh multi-week lows.** Buying Bitcoin at 10-50 day lows gave low or negative returns from February 2022 to August 2024, while buying at highs kept working ([Quantpedia](https://quantpedia.com/revisiting-trend-following-and-mean-reversion-strategies-in-bitcoin/)). This supports a veto on Strategy 1 longs when the swept low is also a multi-week low, and a flag on Strategy 2 for breakouts that are also multi-week highs.
- **Aggressive flow on the trigger bar.** On 183 Binance pairs, 15-minute moves reverse more often after aggressive taker flow, and more so as the flow grows. The edge is about 1.3 basis points against a 5 basis point cost, so it is useful only as an input to a setup with a larger payoff ([Kitron & Wengrowicz](https://arxiv.org/abs/2608.21888)).
- **Time of week in New York time.** Trend following in Bitcoin is strongest from Sunday around 19:00 New York time into Monday and weakest on Sunday morning. The source gives no numbers or costs ([Concretum](https://concretumgroup.com/seasonality-in-bitcoin-intraday-trend-trading/)).
- **Clock effects.** Volatility and volume spike at 00:00, 08:00 and 16:00 UTC, the Binance funding times, and fall on weekends ([Hansen et al.](https://ar5iv.labs.arxiv.org/html/2109.12142)). Order imbalance at quarter-hour opens is reported to predict returns over 4 to 12 hours on Binance perpetuals ([Kim & Hansen](https://arxiv.org/abs/2607.09426)).

## How much to trust this: roughly 90% odds on one result, before counting the 27 tries

The noise in these numbers is larger than any difference between models. A bootstrap (re-drawing the months of history thousands of times to see how much a result moves by chance) puts the live Strategy 2 recipe's own PF anywhere from **1.43 to 2.39** at the live threshold. Against that, the regressor's gain has a middle estimate of +0.17 PF, a 90% range of -0.06 to +0.41, and an 89% chance of being above zero. At the top-10% threshold the chance is 93%. Neither clears the usual 95% bar ([own experiments](../research_notes/ML%20upgrades%20for%20both%20strategies/own_model_experiments.md)).

Those odds are also too generous, because they ignore how many models were tried. This round tested about 14 variants for Strategy 2 and 13 for Strategy 1, over 4 thresholds, on the same history. A standard rule of thumb says five years of daily data supports about 45 variations before the best one looks good by chance alone ([Bailey et al.](https://carmamaths.org/jon/backtest.pdf)). Earlier rounds of this project already spent part of that budget, including 34 exit variants on Strategy 1. One variant in 27 showing a gain of this size by luck is plausible.

My confidence in each conclusion is as follows.

| Conclusion | Confidence | Why |
|---|---|---|
| The live models are near the ceiling for these methods | High | Ten Strategy 2 and eleven Strategy 1 alternatives failed to beat them clearly; the literature agrees |
| Gradient boosting, "big winner" labels, blends and the 13 extra features do not help | High | Consistently equal or worse across thresholds |
| More selectivity does not raise Strategy 1's PF | Medium to high | Flat PF across three levels |
| The R-predicting regressor improves Strategy 2 | Low to medium | Stable across seeds and thresholds, but the gain is all in 2025-26 and mostly SOL |
| Positioning features improve Strategy 1 | Low | Consistent direction, small size, short history for ETH and SOL |

Two further limits apply to every figure. Outcomes were simulated on 15-minute and 1-hour bars with fixed costs, and real slippage on breakout bars is likely worse. And Strategy 2's total leans on a few trades: three in August 2026 made +35R, +28R and +24R.

## What to do next

Keep both live model files as they are. Everything below runs on paper beside them.

1. **Paper-trade the Strategy 2 regressor as a shadow.** Score every breakout with both models at the same top-7% threshold and log both decisions. The trades where the two disagree carry the information. At about 2.3 trades a week, a year gives roughly 120 trades, which can expose a broken model but cannot confirm a +0.17 PF gain (my estimate from the bootstrap range). Write down in advance what would end the trial: for example, the shadow trailing the live model on disagreed trades after 50 of them.
2. **Paper-trade the Strategy 1 positioning model the same way.** It overlaps with the top-trader filter that is already a paper flag, so log both and see whether the model adds anything beyond the simple rule.
3. **Shadow-log a looser Strategy 1 threshold.** Taking the top 50% of setups is a threshold choice, not a model change. Track its hypothetical trades and drawdown beside the live setting before deciding.
4. **Test a short, fixed list of new features, and no more.** In order of published support: the multi-week-low veto for Strategy 1 longs and the multi-week-high flag for Strategy 2; taker imbalance multiplied by the signed return on the trigger bar; hour of week in New York time; minutes to funding. Fix the list before running anything and count every variant.
5. **Raise the bar for the next round.** Keep a written tally of every variant tried. Judge each by a month-block bootstrap of the gain, not by headline PF. Require a win in both development and holdout, across neighbouring thresholds and seeds. Treat all of 2027 as untouched test data. A stricter check called combinatorial purged cross-validation, which scores a model on many different train/test splits, controlled false discoveries better than walk-forward in one simulation study ([Arian et al.](https://doi.org/10.1016/j.knosys.2024.112477)); use it to choose between variants.
6. **Do not size positions by model score yet.** Research shows score-based sizing helps only when the scores are well calibrated ([Meyer et al.](https://github.com/hudson-and-thames/meta-labeling)). First check whether higher-scored trades inside the selected set earn more R in every year. Strategy 1's flat PF across selectivity levels suggests they do not.

## Conclusion

The search for a better model has mostly shown where the edge is. For Strategy 1 it sits in the rules around the model: the setup definition, the Fear & Greed gate and the 12h time stop. For Strategy 2 it sits in the threshold that keeps only the top 7% of signals. Swapping the algorithm moved profit factor by less than the measurement can resolve.

The one idea with some pull is to match what the model predicts to what pays you. Strategy 2 earns its money from a few large trades, and the candidate that asked "how large" instead of "win or lose" was the only one to show a repeatable gain. That is a reason to paper-trade it and wait. With about 120 breakout trades a year, patience and a written trial count will protect your results more than any further model search on the same six years of data.
