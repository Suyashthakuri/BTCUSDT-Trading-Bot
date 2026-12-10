# Exit Methods for Reversal Trades at S/R (W/M double bottoms/tops at PDL/PWL, PDH/PWH): Evidence Review

Context: 15m BTC/ETH/SOL perps. Entry on neckline break, fixed stop just beyond the lows/highs, 72h time exit, no target. Backtest: win rate ~32%, avg win +2.4R, avg loss -1.0R, and 72h beat 24h.

Evidence-quality labels: **[A]** peer-reviewed or academic working paper; **[B]** large-sample practitioner statistics (Bulkowski) or a book author's own site; **[C]** blog or forum backtest (single test, usually not out-of-sample); **[I]** my inference.

Two baseline facts for the whole review:
- Expectancy from the trader's numbers is 0.32 x 2.4 - 0.68 x 1.0 ≈ **+0.09R per trade before costs** [I]. That edge is thin. On 15m perps with tight stops, round-trip fees, slippage and funding can be a meaningful fraction of 1R, so every exit variant should be compared net of costs.
- A 32% / 2.4R profile is a **positive-skew, trend-like payoff**. The trade is a reversal at entry, but behaves like a momentum trade after the neckline break [I].

---

## 1. Profit targets for reversal patterns (opposite boundary, measured move, fixed R) and Bulkowski statistics

### Takeaway
Bulkowski's data (daily US stocks, not crypto) shows the measured move is reached only about 43-73% of the time, depending on variant. Double tops reach it much less often (43-64%) than double bottoms (69-73%). A measured-move target would therefore cap the right tail on a large share of trades. I found no evidence on "opposite range boundary" (previous-day high) targets, and no crypto-specific double-bottom study.

### Cited Findings
- **[B] Adam & Eve double bottom:** 69% meet the measured-move price target (1,020 "perfect trades"); break-even failure rate 12%; average rise 43%. Without waiting for confirmation (a close above the peak between the valleys), there is a 48% chance price keeps falling without confirming — [Bulkowski, aedb](https://www.thepatternsite.com/aedb.html) (page blocked to fetch; figures via search snippet)
- **[B] Eve & Adam double bottom:** 72% meet the price target (759 trades) — [Bulkowski, eadb](https://www.thepatternsite.com/eadb.html)
- **[B] Adam & Adam double bottom:** 73% meet the price target — [Bulkowski, aadb](https://thepatternsite.com/aadb.html)
- **[B] Eve & Eve double bottom:** fails to rise 5% only 12% of the time, but the failure rate climbs to 23% for a 10% gain and 32% for a 15% gain, and half cannot reach 30%. This shows a steep decay in the probability of large moves — [Bulkowski, Trading Quiz](https://www.thepatternsite.com/TradingQuiz.html)
- **[B] Eve & Eve double top:** break-even failure rate 20%; average decline 16%; pullback rate 65%; only **43% meet the price target** (942 trades) — [Bulkowski, eedt](https://www.thepatternsite.com/eedt.html)
- **[B] Adam & Eve double top:** 21% failure; 16% average decline; 54% meet target (651 trades) — [Bulkowski, aedt](https://www.thepatternsite.com/aedt.html)
- **[B] Adam & Adam double top:** 64% meet target (1,114 trades) — [Bulkowski, aadt](https://www.thepatternsite.com/aadt.html)
- **[B] Confirmation failures:** 50% of double bottoms in bear markets and 44% in bull markets failed to confirm — [Bulkowski, Confirmation](https://www.thepatternsite.com/Confirmation.html)
- **[C] Conflicting secondary figures:** one site quotes a "64% failure rate" for double bottoms, another says 64% is the upward-breakout rate. These secondary figures are unreliable — [learn-crypto-trading cheat sheet](https://learn-crypto-trading.github.io/chart-patterns); [tapeboard](https://tapeboard.com/glossary/what-is-a-double-bottom)
- **[A] No crypto double-bottom study found.**
  - The closest paper is on chart patterns in early Bitcoin (Mt.Gox intraday data); I did not see its findings — [Financial Innovation 2025](https://ideas.repec.org/a/spr/fininn/v11y2025i1d10.1186_s40854-025-00763-2.html)
  - A thesis testing 3,312 intraday rules on 5-min BTC found significant profitability after data-snooping and cost adjustment, but "highly unstable and declines over time" — [Erasmus thesis](https://thesis.eur.nl/pub/41546/Bakker.pdf)
  - A 2020 JRFM study found daily trading more profitable than intraday, and buy-and-hold beat intraday rules — [JRFM 2020](https://ideas.repec.org/a/gam/jrisks/v8y2020i2p44-d354452.html)

### Inferences
- [I] On Bulkowski's numbers, a full measured-move target is missed 30-57% of the time. The trader's edge comes from a minority of +2.4R-average runs, so a fixed target at the measured move or at the previous-day high would likely convert some losers into small winners. It would also truncate the runs that pay for everything. This is directly testable: compute each trade's maximum favourable excursion (MFE) in R within 72h, and the R distance to PDH / measured move at entry.
- [I] Bulkowski's double tops reach target markedly less often than double bottoms. On crypto this argues for testing long and short exits separately rather than mirroring them.
- [I] The bull/bear dependence of confirmation failure suggests conditioning targets on higher-timeframe regime (see section 5).
- [I] Bulkowski's stats are on daily stocks with percent moves over weeks. On 15m crypto, a "pattern" at PDL is a much smaller structure, so these numbers transfer only directionally.

### Gaps
- No source found on hit rates of opposite-range-boundary targets (PDH after a PDL double bottom), and none on fixed-R targets for pattern trades.
- No crypto or intraday Bulkowski-equivalent statistics.
- The Bulkowski pages returned HTTP 403, so the figures come from search snippets of his own pages and were not read in full.

---

## 2. Trailing stops (ATR/chandelier, swing-low, Parabolic SAR) and academic stop-loss evidence

### Takeaway
The academic theory is clear: a stop or trailing rule lowers expected return if prices are a random walk or mean-reverting. It can raise expected return only when there is momentum or regime-switching. Crypto evidence on stops in momentum strategies is positive but mixed. Practitioner tests find that trailing stops hurt mean-reversion systems and may help trend systems with distant targets. The trader's positive-skew, longer-hold-is-better profile looks like the "momentum after break" case where trailing could help. That must be tested, not assumed.

### Cited Findings
- **[A] Kaminski & Lo (2014, Journal of Financial Markets 18:234-254):**
  - Under a random walk, simple stop-loss rules always lower expected return. With momentum and/or regime-switching, they can add value. At longer sampling frequencies, certain stop-loss policies "can increase expected return while substantially reducing volatility."
  - The authors' interpretation is that stop-loss rules exploit conditional momentum following periods of losses.
  - Sources: [IDEAS/RePEc](https://ideas.repec.org/a/eee/finmar/v18y2014icp234-254.html); [MIT DSpace](https://dspace.mit.edu/handle/1721.1/114876)
- **[A] Han, Zhou & Zhu, "Taming Momentum Crashes: A Simple Stop-Loss Strategy":**
  - With a 10% stop, the worst monthly loss of equal-weighted US momentum falls from -49.79% to -11.34% (1926-2011). The Sharpe ratio rises from 0.165 to 0.369.
  - Caveats: results are gross of costs, and CXO flags data snooping in the threshold choice and frictions.
  - Sources: [CXO Advisory](https://www.cxoadvisory.com/technical-trading/stop-losses-to-avoid-stock-momentum-crashes/); [Alpha Architect](https://alphaarchitect.com/2016/08/taming-the-momentum-roller-coaster-fact-or-fiction/)
- **[A] Sadaqat & Butt (2023, Journal of Behavioral and Experimental Finance 39):**
  - Stop-loss rules applied to cross-sectional momentum in 147 cryptocurrencies (Jan 2015-Jun 2022) gave "exceedingly higher returns, Sharpe ratio and alphas", across all market states.
  - Their explanation is that the stop acts as self-control against the disposition effect.
  - Sources: [IDEAS](https://ideas.repec.org/a/eee/beexfi/v39y2023ics2214635023000473.html); [IBA](https://sbs.iba.edu.pk/stop-loss-rules-momentum-payoffs-cryptocurrencies.php)
- **[A] Contradicting evidence:** Nadarajah & Chu (2017, Economics Letters) found stop-loss rules roughly halved both volatility and returns for crypto investments. Kaya & Mostowfi (2022) found a hump-shaped relation between stop threshold and Sharpe in long-only crypto low-volatility portfolios. Both are as summarised by a search; the full text was not read — [Kaya & Mostowfi, ZHAW](https://digitalcollection.zhaw.ch/bitstream/11475/23853/3/2022_Kaya-Mostowfi_Low-volatility-strategies-cryptocurrencies_frl.pdf); [Econ Letters entry](https://ideas.repec.org/a/eee/ecolet/v191y2020ics0165176519304227.html)
- **[A] Crypto intraday dependence is mixed in sign:**
  - De Nicola (Ledger 2021) finds significant negative autocorrelation at 1h, 2h and 4h in BTC (mean reversion), stronger after larger moves. He attributes it to overreaction and cascading liquidations — [Ledger](https://ledger.pitt.edu/ojs/ledger/article/view/213)
  - Shen & Urquhart find intraday time-series momentum in BTC, strongest in the highest-volume or highest-volatility sessions — [Reading](https://centaur.reading.ac.uk/100181)
  - Corbet & Katsiampa report asymmetric mean reversion at minute-to-weekly frequencies — [SHU](https://shura.shu.ac.uk/23470/1/Asymmetric_Mean_Reversion_of_Bitcoin_Price_Returns.pdf)
- **[A] Trailing exits in crypto trend-following:** a 2026 arXiv paper on adaptive crypto trend-following cites Kaminski & Lo for trailing exits. I did not extract its results — [arXiv 2602.11708](https://arxiv.org/html/2602.11708v1)
- **[C] Trailing stops on mean-reversion systems:**
  - On a mean-reverting RSI system, none of 8 management rules (break-even, trailing, partial close, etc.) beat the plain fixed stop and target. The trailing stop had the best win rate (81%) but earned about half the profit. The author caveats that a trend strategy with a far target "is a different animal" — [MQL5 blog](https://www.mql5.com/en/blogs/post/782899)
  - On an MA-crossover system, a profit target beat a trailing stop, and trailing stop plus target together was the worst — [StockCharts, Arthur Hill](https://my.stockcharts.com/articles/arthurhill/2017/05/systemtrader---trailing-stops-versus-profit-targets-for-a-moving-average-crossover-system.html)
  - An IBKR Quant piece calls the trailing stop "easily the most overrated" exit type (page blocked; snippet only) — [IBKR Quant](https://www.interactivebrokers.com/campus/ibkr-quant-news/exiting-your-trades-what-works-best/)
- **[C] Crypto trailing vs fixed stops:**
  - A BitMEX XBTUSD simulation found no strong link between stop performance and autocorrelation — [QFX Research, Medium](https://medium.com/qfx-research/optimal-stop-loss-for-crypto-trading-6180343f10f5)
  - A crypto-bot backtest by one individual reported trailing stops ~8% worse than a fixed stop — [dev.to](https://dev.to/trendrider/i-tested-4-stop-loss-methods-on-my-crypto-bot-heres-what-actually-works-47i0)

### Inferences
- [I] Kaminski-Lo gives the testable criterion. Trailing helps only if post-entry returns show positive autocorrelation over the holding window. Measure the autocorrelation of 15m/1h returns *conditional on being in a trade after the neckline break*, not unconditionally. Unconditional BTC hourly returns lean mean-reverting (De Nicola), which would argue against tight trails.
- [I] "72h beats 24h" is direct evidence that winners keep extending beyond a day. A tight trail (for example 1-2x ATR(15m) or the last 15m swing low) is likely to be whipsawed by the documented 1-4h mean reversion before the multi-day run develops. Wide trails are more plausible candidates:
  - a chandelier at 3-5x ATR on 1h/4h bars
  - a trail of 1h/4h swing lows
  - a trail that activates only after +1.5-2R MFE
- [I] Parabolic SAR accelerates by construction, so it tightens fastest exactly when a trend extends. For a strategy whose profits come from long runs, it is the trailing variant most likely to cut winners. No direct evidence was found, so test it last.
- [I] Shen & Urquhart's finding (momentum concentrated in high-volume, high-volatility sessions) suggests trailing may work better on trades entered during high-volume sessions or after volatility expansion.

### Gaps
- No peer-reviewed study of ATR/chandelier, swing-low or Parabolic SAR exits on intraday crypto was found.
- Kaminski-Lo full text (PDF) was not retrievable; the details come from the abstract.
- Han-Zhou-Zhu and Sadaqat-Butt are cross-sectional momentum portfolio studies. They are not single-trade pattern exits, so they transfer only directionally.

---

## 3. Breakeven stops, time stops and partial profit-taking

### Takeaway
The best practitioner evidence, a large-sample multi-symbol test, finds that breakeven stops roughly break even: the R saved on losers is offset by the R cut from winners, and expectancy does not improve. Breakeven pays only if a high share of trades that revisit entry would have gone on to the full stop. Time stops are well established for mean-reversion edges. For this strategy, a long time exit is evidently helpful, and an *early* "not working" time stop is untested. Partial profit-taking raises win rate cosmetically but caps the tail.

### Cited Findings
- **[C, large sample] Breakeven stop test** (EMA-cross entry, 1.5x ATR stop = 1R, 2R target; XAUUSD 2010-2026 with 1,622 trades, USDJPY 936 trades, EURUSD 519 trades):
  - At a +1R trigger, gold saved +264.6R on 253 losers but gave up -260.9R on 128 winners (net +3.7R). USDJPY netted -21.0R and EURUSD -24.0R.
  - Profit factor was equal or lower in all 12 breakeven runs. The predicted change in mean R stayed between -0.015R and +0.001R at every trigger from 0.25R to 2R.
  - Breakeven pays only if more than two-thirds of trades returning to entry would have hit the stop (observed share: 59.8-66.4%). Win-rate swings of 20-57% were classification artefacts.
  - Source: [MQL5 blog, breakeven test](https://www.mql5.com/en/blogs/post/783337)
- **[C] Mechanical breakeven at +1R** reduces average profit per trade, because the scratches cost more expectancy than the avoided losers save (concept page, no study cited) — [LuxAlgo](https://www.luxalgo.com/library/concept/breakeven-move-rules/)
- **[C] Partial exits:** a high frequency of taking partial profit can coexist with a negative full-setup average — [MQL5, two-position FX exit](https://www.mql5.com/en/blogs/post/781462)
- **[B] Time exits for mean reversion:**
  - Exiting after exactly X days, or using a floating target plus a time stop, held up well.
  - "The bulk of mean-reversion edges express themselves within 1 to 3 weeks, rarely beyond" (on daily equities).
  - Source: [Mechanical Trading Systems (Wiley), ch. 4](https://www.oreilly.com/library/view/mechanical-trading-systems/9780471730972/chapter04-sec001.html)
- **[A/B] Triple-barrier framing** (López de Prado): profit barrier, stop barrier and time barrier, with horizontal barriers scaled to estimated volatility — [arXiv 2303.04581](https://arxiv.org/pdf/2303.04581)
- **[C] Sample size:** R-multiple distributions need hundreds to thousands of trades to be meaningful — [MQL5/LuxAlgo summaries via search](https://www.luxalgo.com/library/concept/r-multiple-framework.md)

### Inferences
- [I] Breakeven break-even condition for this trader. Let *p* be the share of trades that touch the breakeven trigger, return to entry, and would then have hit the full stop.
  - Breakeven adds value roughly when *p* x 1R > (1 - *p*) x (average final R of the trades it scratches).
  - If the scratched trades would have averaged ~2.4R, the threshold is *p* > 2.4/3.4 ≈ **71%**. That is higher than the ~2/3 in the MQL5 test, because the winners here are larger. Breakeven is therefore less likely to help this strategy than the 2R-target system tested.
- [I] **Early time stop ("not working after N bars"):**
  - This is the most promising untested variant for a positive-skew pattern trade. If the neckline-break trade has not reached, say, +0.5R MFE within N hours, exit at market rather than holding toward -1R.
  - Under a 32% win rate, losers are 68% of trades. Shaving the average loser from -1.0R to -0.8R adds ~+0.14R per trade, more than the current total edge.
  - Risk: some eventual big winners start slowly. Measure this directly as the MFE/MAE path of winners versus losers by bar count.
- [I] **Partial profit-taking** (for example 50% at +1R, the rest held 72h) mechanically converts a share of the right tail into a fixed +1R. With profits concentrated in a minority of runs, it is expected to reduce expectancy while lowering variance. Test it as a risk-preference choice, not an edge improvement.
- [I] Because 72h > 24h, the current time exit might be extended further (96h, 120h, or "exit at weekly boundary"). Watch for overfitting (section 4).

### Gaps
- No academic study of breakeven stops or partial exits was found; the evidence is practitioner backtests on FX/gold.
- No crypto-specific time-stop evidence was found.

---

## 4. Exit choice vs positive skew; practitioner views; exits as an overfitting source

### Takeaway
Practitioner consensus, in Tharp's R-multiple framing, is that low-win-rate systems live on the right tail, so exits that truncate winners can destroy expectancy. A target, breakeven or partial exit raises win rate while often lowering mean R. Exit parameters (barrier widths, trail multipliers, target multiples) are a recognised overfitting source. López de Prado argues they should be derived from a model of the price process rather than grid-searched.

### Cited Findings
- **[B] Van Tharp's framing:**
  - R is the initial risk defined by the stop, and expectancy is the mean R-multiple.
  - "Cutting losses short and letting profits run" is critical to profitability.
  - High win-rate systems are not what drives success.
  - Sources: [Tharp material (Scribd)](https://www.scribd.com/document/500899652/Expectancy); [R-multiples summary](https://twoquants.substack.com/p/r-multiples-and-expectancy)
- **[C] Win rate vs mean R:** trend systems right 30-40% of the time depend on skewed R-multiples. More distant targets raise average winner R but fill less often — [TradingView R-multiple distributions](https://tw.tradingview.com/chart/ESU2022/2BTfafRw-R-Multiple-Distributions-The-Mathematics-of-Successful-Trading); [LuxAlgo](https://www.luxalgo.com/library/concept/r-multiple-framework.md)
- **[C] Judge exits on net profit, mean R and drawdown, not win rate.** Exit rules that maximised win rate (trailing stop at 81%) halved profit — [MQL5](https://www.mql5.com/en/blogs/post/782899); [MQL5 breakeven](https://www.mql5.com/en/blogs/post/783337)
- **[A] Overfitting exits:**
  - Carr & López de Prado (2014), "Determining Optimal Trading Rules without Backtesting": calibrating profit-taking and stop-loss by backtest contributes to backtest overfitting. They derive optimal rules from a fitted discrete Ornstein-Uhlenbeck process instead — [arXiv 1408.1159](https://www.arxiv.org/pdf/1408.1159)
  - Lipton & López de Prado (2020) give a closed-form solution for finite-maturity mean-reverting strategies — [arXiv 2003.10502](https://arxiv.org/pdf/2003.10502)
  - Testing many barrier distances "can lead to overfitting" — [arXiv 2311.09148](https://www.arxiv.org/pdf/2311.09148)
- **[A] Data-snooping at scale in crypto:** a 2024 study evaluated 75,360 technical rules (daily and intraday) with false-discovery-rate control — [RePEc reveco v93](https://econpapers.repec.org/RePEc:eee:reveco:v:93:y:2024:i:pb:p:858-874)

### Inferences
- [I] An exit grid (targets x trail multipliers x time stops x breakeven triggers) easily reaches hundreds of combinations on a +0.09R edge. The best in-sample combination will very likely be noise. Mitigations:
  - fix a small pre-registered set of exits
  - use walk-forward or combinatorially purged cross-validation
  - require the improvement to hold across BTC, ETH and SOL and across long and short sides
  - report mean R with confidence intervals
- [I] The MFE/MAE decomposition of existing trades is a low-overfitting diagnostic. It shows what any target or trail *could* have captured without optimising parameters.

### Gaps
- I did not retrieve primary text from Kaufman (*Trading Systems and Methods*), Chan (*Algorithmic Trading*) or Carver (*Systematic Trading*, *Leveraged Trading*) on exits. Their specific recommendations are unverified here and should not be quoted without checking the books.
- Alvarez Quant Trading, Robot Wealth and Quantpedia exit studies did not surface in searches.

---

## 5. Regime-adaptive exits (volatility, trend strength, sentiment)

### Takeaway
There is theoretical support that the right exit depends on regime: stops help under momentum or regime-switching and hurt under random walk or mean reversion (Kaminski-Lo). Crypto intraday momentum concentrates in high-volume, high-volatility sessions. Volatility-scaled barriers are standard in the triple-barrier method. I found no study that directly tests switching between target and trailing exits by regime on crypto.

### Cited Findings
- **[A]** Stop-loss value depends on the return process: negative under a random walk, potentially positive under momentum or regime-switching — [Kaminski & Lo, IDEAS](https://ideas.repec.org/a/eee/finmar/v18y2014icp234-254.html)
- **[A]** BTC intraday momentum is strongest in the highest-volume or highest-volatility sessions and is driven by liquidity provision — [Shen & Urquhart](https://centaur.reading.ac.uk/100181)
- **[A]** BTC 1-4h returns show significant mean reversion, larger after big moves — [De Nicola, Ledger 2021](https://ledger.pitt.edu/ojs/ledger/article/view/213)
- **[A]** BTC autocorrelation decay differs across volatility-change regimes (2019-2022) — [arXiv 2402.11930](https://www.arxiv.org/abs/2402.11930v1)
- **[A/B]** Triple-barrier horizontal barriers are typically set as functions of estimated volatility — [arXiv 2303.04581](https://arxiv.org/pdf/2303.04581)
- **[B]** Double-bottom confirmation failure differs between bull (44%) and bear (50%) markets — [Bulkowski, Confirmation](https://www.thepatternsite.com/Confirmation.html)
- **[A]** Sadaqat & Butt report that crypto stop-loss momentum outperformed in all market states — [IDEAS](https://ideas.repec.org/a/eee/beexfi/v39y2023ics2214635023000473.html)

### Inferences
- [I] Testable regime switches, few parameters and pre-registered:
  - **Higher-timeframe trend filter.** If the 4h/daily trend agrees with trade direction (a W in an uptrend), use a wide trail or the 72h hold. If the trade is counter-trend (a W at PDL in a daily downtrend), use the opposite range boundary (PDH) or a ~1.5-2R target plus an early time stop, since the move is more likely to be a mean-reversion bounce.
  - **Volatility regime.** Use ATR percentile at entry, or realised-vol expansion versus contraction. Express targets and trails in ATR rather than fixed R, so they scale with regime.
  - **Session/volume.** Entries during high-volume sessions (US open overlap) are candidates for trailing exits, given Shen & Urquhart's finding.
  - **Sentiment/positioning** (funding rate, OI change, long/short ratio) as a switch: no exit-specific evidence was found. Treat it as exploratory and validate out-of-sample.
- [I] A diagnostic before building switches: split existing trades by regime and check whether the R distribution differs (for example, are the big +R runs concentrated in trend-aligned trades?). If it doesn't differ, a regime switch adds only overfitting risk.

### Gaps
- No study was found testing regime-conditional switching between target and trailing exits, in crypto or elsewhere.
- No evidence was found on sentiment-based exit rules for crypto perps.
- No crypto-perp-specific evidence was found on how funding costs over 72h holds affect exit choice.
