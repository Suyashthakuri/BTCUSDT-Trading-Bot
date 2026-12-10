# Trader-Positioning and Derivatives Data as Short-Horizon (hours to 3 days) Predictors for BTC/ETH/SOL

Evidence-quality labels used: [PEER] = peer-reviewed journal; [WP] = working paper / preprint (SSRN, arXiv, BIS, CEPR); [THESIS] = dissertation; [LOW-JOURNAL] = low-tier or unvetted journal; [VENDOR] = data-vendor or research-desk note; [NEWS] = media commentary. OOS = out-of-sample. Research was done in December 2026. Several key PDFs (SSRN, ScienceDirect, CryptoQuant) returned 403, so some findings come from abstracts or search summaries and are flagged as such.

## Funding rates: does extreme funding work as a contrarian signal, and how do funding and returns relate at short horizons?

### Takeaway
The best short-horizon evidence is one-sided. Extreme negative funding (shorts paying) is followed by about +0.5% average BTC returns over the next 24h, which is contrarian and bullish. Extreme positive funding shows no comparable short-horizon bearish effect on average. High funding/carry predicts crash risk over longer horizons. Funding itself mostly reflects past returns (trend-chasing), so part of its "signal" may just be ordinary return reversal or momentum. None of the studies found reports a net-of-cost, out-of-sample trading result at the hours-to-3-days horizon.

### Cited Findings
- **Memon, Anklesaria-Dalal & Mishra (Aug 2026), "Extreme Perpetual Futures Funding and Subsequent Bitcoin Returns: Intraday Evidence from Binance"** [LOW-JOURNAL: *Advanced International Journal of Multidisciplinary Research*, Vol. 4]. Sample: Binance BTCUSDT perp funding from 10 Sep 2019 to 10 Aug 2026, with spot sampled every 15 min. "Extreme" means the bottom or top decile of funding ranked within a trailing 180-day window. Horizons tested: 15m, 1h, 4h, 8h and 24h after settlement.
  - After extreme negative funding, the average 24h BTC return is **+0.506%**. This is significant under t-tests, Wilcoxon tests and directional tests, and survives false-discovery-rate adjustment.
  - Controlling for the pre-settlement 4h return (HAC regression), extreme negative funding adds about **0.49 pp** of 24h return.
  - **No comparable effect after extreme positive funding.**
  - The authors call the funding-return relation "nonlinear, asymmetric, horizon-dependent."
  - There is no true OOS test, only non-overlapping-window robustness checks, and transaction costs are not addressed.
  - Source: [ScholarBro abstract page](https://mail.scholarbro.com/p/241808-extreme-perpetual-futures-funding-and-subsequent-bitcoin-returns-intr)
- **Possible counterpoint in the same journal (AIJMR, 2026).** A search summary described a paper asking whether extreme funding states carry information beyond ordinary return reversal, and said its findings point to reversal. I could not read the PDF (the text was compressed), so I could not confirm this. It may even be the same Memon et al. paper. Treat it as unverified. — [AIJMR PDF](https://www.aijmr.com/papers/2026/4/1493.pdf)
- **He, Manela, Ross & von Wachter, "Fundamentals of Perpetual Futures"** [WP, arXiv 2212.06888, v2 Jan 2023]. Data: hourly Binance, 2019/2020 to Nov 2022, for BTC, ETH, BNB, DOGE and ADA. Source for all items below: [arXiv](https://arxiv.org/html/2212.06888v2)
  - The mean absolute futures-spot spread is roughly 60–100% per year. It co-moves across coins and narrowed sharply in 2022.
  - Past returns explain the futures-spot gap with **time-series R² above 50%** for BTC and ETH (using 4-month average returns). Positive past returns go with futures trading rich. The authors read this as extrapolative demand for leverage. The Fear & Greed index adds little once past returns are controlled.
  - A random-maturity arbitrage strategy earns Sharpe ratios of about 1.8 (BTC) and 2.7–2.8 (ETH) even with high costs. Its thresholds are refit monthly on the prior 6 months, which makes it a quasi-OOS test.
  - A high-frequency event study around funding payments earns about **1.5 bp per event** (about 16% per year gross). The authors note that the funding sign predicts short-term price drops around payment times. Trading costs of about **3 bp** eat a substantial share of this.
- **Schmeling, Schrimpf & Todorov, "Crypto carry"** [WP, BIS Working Paper 1087, April 2023, revised Oct 2025; also CEPR DP 20719]. Sources: [BIS page](https://bis.org/publ/work1087.htm), [IDEAS](https://ideas.repec.org/p/bis/biswps/1087.html)
  - Carry averages above 10% per year and can reach 40–60% per year.
  - It is driven mainly by convenience yield: trend-chasing smaller investors seeking leveraged upside, combined with scarce arbitrage capital.
  - **High carry predicts future price crashes**, and rising carry coincides with a higher price of crash insurance.
  - I could not extract the horizon or coefficients from the full PDF. The abstract frames this as crash risk, not as an intraday signal.
- **Carry decay (arXiv 2510.14435, 2025)** [WP]. The Sharpe ratio of the crypto carry trade was reported at about 6.45 over 2020–2025 but turned negative in 2025, so funding premia are not guaranteed. — [arXiv](https://arxiv.org/pdf/2510.14435)
- **Inan (2025), "Predictability of Funding Rates"** [WP, SSRN 5576424]. Funding rates on Binance and Bybit are forecastable OOS: double-AR models beat a no-change benchmark. This concerns forecasting funding itself, not price returns. — [SSRN](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=5576424)
- **Palazzi, Junior & Klotzle** [WP, SSRN 6725492]. Daily data, 2014–2025. The search abstract says crypto-native valuation and positioning variables (MVRV, funding rates, open interest) "predict Bitcoin returns in every regime." This is daily-frequency, and I could not confirm the sign or OOS details (403). — [SSRN](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=6725492)

### Inferences
- For a W double bottom at the previous-day or previous-week low (long mean reversion), **negative or deeply negative funding at the second low is the best-supported confirming filter**. The direction of the effect (bullish after negative funding) and its horizon (around 24h) match the strategy's holding window.
- Using high positive funding to filter M-top shorts is weakly supported at the 24h horizon. It is better supported as a background crash-risk or regime flag over longer horizons (BIS).
- Because funding is largely a function of past returns (R² above 50%), any backtest should control for the prior move. Otherwise, the funding filter may just be re-labelling "price already fell a lot."
- For breakouts, near-neutral funding at breakout time (no crowding) is a plausible but untested filter. I found no study of funding as a breakout filter.
- The effect sizes (about 50 bp per day, about 1.5 bp around funding events) are small relative to Binance taker fees of about 4–5 bp per side plus slippage. Use funding only as a filter on trades that already have an edge, not as a standalone signal.

### Gaps
- I found no peer-reviewed study of extreme funding versus 1–72h returns for ETH or SOL specifically. No study reports net-of-cost OOS results at this horizon.
- I could not verify the AIJMR "reversal, not information" counterpoint.
- I could not get the BIS crash-predictability horizon or coefficients from the PDF.
- No Kaiko or Glassnode forward-return statistics on funding extremes were found.

## Open interest: OI build-up with price, OI flushes after liquidations, and what follows. Useful for breakouts or reversals?

### Takeaway
Academic evidence on OI at short horizons is thin. Daily-frequency work lists OI among useful predictors. Vendor studies suggest that a large OI flush (deleveraging) after crowded-long funding tends to precede better forward returns than a flush that happens with neutral funding, but the statistics are not robustly published. I found no rigorous test of "OI-confirmed breakouts."

### Cited Findings
- **CryptoQuant "leverage flush" study** [VENDOR, Nov 2026]. Source: [CryptoQuant blog](https://cryptoquant.com/blog/6b00240125900016f06619dd-Bitcoin-Funding-Rates-and-Open-Interest-How-to-Read-a-Leverage-Flush). I only saw a search summary because the full page returned 403, so the full results table is unverified.
  - Data: all-exchange daily data, Jan 2020 to Nov 2026.
  - A "flush" is a daily OI change more than 2 standard deviations below its trailing 365-day mean. "Crowded longs" means the prior 7-day average funding is above 0.01%.
  - The funding reading before the flush carries much of the signal. A large flush in Aug 2024 with near-neutral funding was followed by a further **−9.9% over 30 days**.
- **Glassnode** [VENDOR]. Its LPOC metrics infer whether leverage is opening or closing from the price × OI quadrant. A sharp OI drop with funding at the bottom of its range is described as a "healthy reset." This is a framework, not forward-return statistics. — [Glassnode Insights](https://insights.glassnode.com/leverage-position-openings-and-closures)
- **In-cascade dynamics** [WP, arXiv 2608.03616, 2026]. Across seven BTC perpetual liquidation cascades, the in-cascade signature shows up in liquidity: price impact spikes and **open interest clears**. — [arXiv](https://arxiv.org/html/2608.03616v1)
- **Palazzi et al.** [WP]. OI is among the crypto-native variables reported to predict BTC returns (daily). Sign and OOS are unverified. — [SSRN](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=6725492)
- **Non-crypto background:** Hong & Yogo [WP, later published] show that futures open-interest growth predicts commodity returns. — [SSRN](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=1364674)

### Inferences
- **Mean reversion (W at a prior low):** a large OI drop into the second low is a candidate confirmation filter, especially with funding falling from positive toward negative. It signals that forced or voluntary deleveraging is done. The logic is plausible, but the evidence is vendor-grade and mostly at multi-day to 30-day horizons.
- **Breakouts:** a rising-OI breakout (new positions opening) versus a falling-OI breakout (short-covering) is the standard practitioner distinction, but it is untested in the literature I found. A breakout driven by OI decline (short squeeze) may fade sooner. This is a hypothesis to backtest, not a finding.

### Gaps
- No academic study tests price × OI quadrants at a 1–72h horizon on BTC, ETH or SOL.
- I could not retrieve CryptoQuant's event-count, median-return and hit-rate table.
- No Coinglass or Kaiko OI studies with forward returns were found.

## Long/short ratios (global account ratio, top-trader account and position ratios) and taker buy/sell ratio

### Takeaway
**I found no academic or rigorous vendor study testing Binance's long/short account ratio or top-trader ratios as return predictors.** The "retail account ratio is contrarian" idea is practitioner folklore. Taker-side order-flow imbalance, which is closely related to the taker buy/sell ratio, does have academic support. It shows short-run reversal (minutes to about 30 min) and then **continuation over about 4–12h**, but the effects are only a few basis points, small relative to fees.

### Cited Findings
- **Long/short ratio media and vendor commentary** [NEWS/VENDOR]:
  - The account ratio counts accounts, not size, so it is dominated by retail. It is "often read as contrarian" at extremes. Some guides say it is "a sentiment indicator, not a predictive tool," and that neutral readings predict volatility rather than direction. — [CryptoRank feed](https://cryptorank.io/news/feed/dd36b-bitcoin-perpetual-futures-long-short-ratios-top-exchanges-2), [CoinStats](https://coinstats.app/derivatives/long-short-ratio/)
  - The global and top-trader ratios often diverge. One Oct 2026 example: global account ratio 0.94 versus top-trader ratio 1.31. — [Blockchain.News](https://blockchain.news/news/20261030-price-prediction-price-op-shorts-paying-longs-as-open-interest)
  - Commentary notes that these numbers describe Binance account cohorts only, not the wider market. — [TokenPost](https://tokenpost.com/news/investing/70994)
- **Kim & Hansen (Aug 2026), "The Quarter-Hour Effect"** [WP, arXiv 2607.09426v2]. Source for all items below: [arXiv](https://arxiv.org/html/2607.09426v2)
  - Data: Binance USDT perps for BTC, ETH, XRP, **SOL**, DOGE and ADA, Jan 2021 to Oct 2024. Taker direction comes from the isBuyerMaker flag, and imbalance is volume-normalized.
  - Order imbalance at quarter-hour openings has a **negative coefficient (reversal) over roughly the first 30 minutes**. It then turns **positive (continuation), peaking at 8–12h**, and is significant at 95% for 4 of 6 contracts at 4–12h.
  - Imbalance measured at 1-minute and 5-minute openings has little content.
  - OOS rolling LASSO (6-month window, monthly refit) reaches an average OOS R² of about 3.4% for opening returns.
  - The lagged-flow component is worth about **5–6 bp**, and the public-signal component about 10–17 bp at 8–12h.
  - **No net-of-cost strategy is presented.** The authors note the predictable component is small relative to the 5 bp taker / 2 bp maker fees.
- **Other microstructure work:**
  - SHAP-based microstructure analysis [WP, arXiv 2602.00776] finds the order-flow-imbalance effect is largely monotone but concave at extremes, and that spreads weaken predictability. — [arXiv](https://arxiv.org/html/2602.00776v1)
  - A Charles University thesis [THESIS] finds that order-book and trade-flow imbalance on BTC perps beat a martingale baseline. — [CUNI](https://dspace.cuni.cz/bitstream/handle/20.500.11956/200516/120505902.pdf?sequence=1)

### Inferences
- Taker buy/sell imbalance is **momentum-type at multi-hour horizons**. For breakouts, a close beyond the 24h, 3d or 7d level accompanied by strongly positive taker imbalance (for longs) is the direction the evidence supports, as a confirmation filter.
- For W bottoms, the analogous signal is taker sell imbalance fading or flipping to buy on the second low. This is not directly tested.
- Retail account long/short ratios should be treated as **untested**. If the trader uses them, they should backtest them as contrarian at extremes (for example, a trailing-percentile rank of the ratio) and expect weak effects. Top-trader position ratios are equally untested.
- A practical issue: Binance's API serves only limited history for these ratios (roughly the last 30 days at 5m–1d granularity). Building a long backtest needs a third-party archive, which limits systematic validation.

### Gaps
- **No study of the Binance global or top-trader long/short ratios was found.** This is a clear evidence gap.
- The exact Binance API history limits for the ratios were not verified in this research; this needs a check.
- No net-of-cost tests of taker imbalance at 1h bars were found.

## Liquidations: do long/short liquidation cascades mark local bottoms or tops?

### Takeaway
The "buy the blood" bounce is plausible from fire-sale theory but **lacks rigorous crypto-specific short-horizon evidence**. Vendor and news tallies suggest partial 24–48h retracement after large long-liquidation events. A K33 study found sub-par 30-day returns after the largest liquidation events, with only about a quarter marking local bottoms. Recent academic preprints study the mechanics of cascades (mark-price feedback, OI clearing) but not tradeable reversals.

### Cited Findings
- **K33 Research, via The Block** [VENDOR, Sep 2025]. After the top 5% of annual liquidation events, BTC averaged **+0.78% over the next 30 days versus a typical 5.9%**. About a quarter of those events coincided with local bottoms, and most were followed by sluggish performance. — [The Block](https://www.theblock.co/news/markets/2025-09-24-whats-next-after-cryptos-fourth-largest-long-liquidation-event-of-2025-372115)
- **OneBulleX** [VENDOR/low quality, methodology unverified]. Across 28 events of $200M+ in liquidations (Jan–Sep 2026), BTC retraced on average **48% of the liquidation-driven decline within 24h and 62% within 48h**. — [OneBulleX](https://www.onebullex.com/explore/crypto-liquidations-7)
- **Lim (2026), "Anatomy of a Crypto Cascade"** [WP, SSRN 6579278]. A minute-level reconstruction of the Oct 2025 crash on Binance and Bybit. Futures led the move, the basis swung about $1,367 within 8 minutes, and the **mark price used to trigger liquidations undershot** spot and futures, creating a feedback loop. — [SSRN](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=6579278)
- **arXiv 2607.27070 (2026)** [WP]. Across seven BTC perp cascades, early-warning signals (critical slowing down in price) appeared in 5 of 7 events but not in the two tariff-driven shocks. No single variable works across all events. — [arXiv](https://arxiv.org/abs/2607.27070)
- **Open-Alpha-Lab study 586** [independent/blog]:
  - It calls the bounce idea "desk folklore rather than a single canonical paper."
  - It grounds the idea in fire-sale and price-pressure literature: Shleifer-Vishny; Coval-Stafford 2007 (JFE); Brunnermeier-Pedersen 2009 (RFS); Nagel 2012 (RFS), which finds reversal premia concentrated in illiquid, stressed periods.
  - Its own neighbouring study finds short-horizon crypto price reversal "weak to absent net of costs."
  - It notes there is no free history of liquidation data.
  - Source: [GitHub](https://github.com/Guillain-RDCDE/Open-Alpha-Lab/blob/main/studies/586-liquidation-cascade/docs/references.md)
- **Single-episode anecdote** [NEWS]. After a record Binance long liquidation in Dec 2026, BTC bounced from about $43.1k to $46.4k. Historical analogues were mixed: about +22% over 90 days after May 2021, about −23% after May 2022. — [36Crypto](https://36crypto.com/bitcoin-recovery-gains-support-as-binance-records-largest-long-liquidation-event/)

### Inferences
- For the W-bottom strategy, a **long-liquidation spike into the first or second low** (ideally with OI dropping sharply and funding turning negative) is the most theory-consistent confirmation of forced, non-informational selling. Expect only a partial retracement (about half within 24–48h, per weak vendor data), not a full trend reversal.
- This supports **taking profit within 24–48h** rather than holding the full 72h. It also does not argue against further downside over 30 days (K33).
- For breakouts, a short-liquidation cascade driving price through a prior high may be a squeeze that fades. This is a hypothesis only.
- Binance's public force-order stream shows only partial data (at most one liquidation order per symbol per second is pushed), so aggregator data such as Coinglass is needed. Data quality is a real constraint.

### Gaps
- No peer-reviewed event study of 1–72h returns after liquidation spikes for BTC, ETH or SOL was found.
- No net-of-cost or OOS results were found.

## Coinbase premium and options skew / put-call ratio / implied vol

### Takeaway
**There is no rigorous published test of the Coinbase premium as a short-horizon return predictor.** It is a widely watched vendor and news indicator. The closest academic analogue is the change in the Grayscale (GBTC) premium, which predicted daily BTC returns. For options, the evidence is mixed. A 2026 thesis finds the Deribit risk reversal (25-delta skew) predicts daily BTC returns, but the effect weakened after Jan 2024. A 2026 hourly Deribit study finds no option signal robustly predicts return direction. There is no study of the put/call ratio itself.

### Cited Findings
- **Coinbase premium** [VENDOR/NEWS]:
  - The index is defined as Coinbase BTC-USD versus Binance BTC-USDT. — [Coinglass](https://www.coinglass.com/pro/i/coinbase-bitcoin-premium-index)
  - Late 2026 readings: about 70–80 consecutive days negative (around −0.12% to −0.20%), with a brief flip positive that was "not sustained." Commentators caution that it does not directly measure total US flows. — [TokenPost](https://www.tokenpost.com/news/investing/70547), [TokenPost](https://www.tokenpost.com/news/investing/66872)
- **Huang, Lin, Lu & Sun, "The Financialization of Cryptocurrencies"** [WP, SSRN 3948407]. The change in the Grayscale Bitcoin Trust premium was the single most significant predictor of daily BTC returns, and this held across liquid exchanges. It is a US-institutional-demand proxy analogous to the Coinbase premium (pre-ETF era). — [SSRN](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=3948407)
- **SMU dissertation, "Bitcoin options risk-reversal predictability" (2026)** [THESIS]. Source: [SMU](https://ink.library.smu.edu.sg/cgi/viewcontent.cgi?article=1885&context=etd_coll)
  - Data: daily Deribit, Apr 2021 to Dec 2025.
  - The risk-reversal t-statistic rises from 1.91 (univariate) to 3.73 (full controls). The butterfly t-statistic goes from 2.13 to 2.34.
  - **The signal attenuates after Jan 2024.** The author attributes this to spot ETFs and institutionalisation.
  - The sign (contrarian versus momentum) was not verified because the full text did not load.
- **Finance Research Letters (2026), "Do hourly Bitcoin options forecast risk beyond a HAR benchmark?"** [PEER].
  - Data: about 56,000 hourly Deribit option-chain snapshots, 2020–2026.
  - **No option signal robustly predicts return direction**, and the 25-delta skew adds little for volatility forecasting.
  - I only saw the search-summary abstract (403).
  - Source: [ScienceDirect](https://www.sciencedirect.com/science/article/abs/pii/S1544612326013814)
- **Hoang & Baur (2020)** [PEER, *J. Futures Markets*]. Deribit implied vol is weaker than GARCH-type models for 1-day volatility forecasts but better at 7–15 days. — [IDEAS](https://ideas.repec.org/a/wly/jfutmk/v40y2020i10p1584-1602.html)
- **Alexander et al., net buying pressure on Deribit** [WP, arXiv 2109.02776]. OTM option flows contain directional information as well as volatility trading. — [arXiv](https://arxiv.org/abs/2109.02776)
- **Put/call ratio** [NEWS/VENDOR]. Only analyst interpretations exist, both bullish and bearish readings. — [The Block](https://www.theblock.co/post/274421/bitcoin-put-call-options-ratio-is-a-bearish-indicator-for-the-market-says-analyst)
  - CryptoQuant's Deribit P/C series starts on 2026-09-08 (historical OI cannot be backfilled), so it cannot support a long backtest. — [CryptoQuant](https://cryptoquant.com/asset/btc/chart/derivatives/options-put-call-ratio-deribit)

### Inferences
- The Coinbase premium is at best a slow regime or context indicator (US spot demand) for BTC. There is no evidence for its use at 15m–1h entry timing. It is irrelevant for SOL and of unclear value for ETH.
- Options skew might work as a daily regime filter (for example, avoid M-top shorts when the skew is strongly call-rich, or vice versa), but the effect is fading and hourly evidence is negative. It is low priority for this strategy.
- Implied vol (DVOL) is more useful for **sizing and stop distance** (expected range) than for direction, given the volatility-forecasting literature.

### Gaps
- No study of the Coinbase premium versus forward returns at any horizon was found.
- No Deribit put/call-ratio predictability study was found.
- The skew sign in the SMU thesis is unverified.
- No ETH or SOL options evidence (SOL options liquidity is thin).

## Which signals are most promising as filters for (a) level mean reversion (W/M at previous-day or previous-week extremes) versus (b) breakouts?

### Takeaway
Ranked by evidence quality and fit to a 15m–1h entry with up to 72h holding:
- **For mean reversion (W bottoms):** (1) extreme negative funding (best evidence: +0.5% per 24h, though from a low-tier journal); (2) long-liquidation spike plus sharp OI drop (theory plus vendor data); (3) fading taker sell imbalance (indirect).
- **For breakouts:** (1) taker buy/sell imbalance in the breakout direction (preprint evidence of 4–12h continuation, tested on BTC, ETH and SOL); (2) OI rising with price and non-extreme funding (practitioner logic, untested).
- Long/short account ratios, the Coinbase premium, put/call ratio and skew have little or no rigorous short-horizon evidence. They should be treated as hypotheses to backtest, not established filters.

### Cited Findings
- Negative-tail funding gives about +0.5% over 24h, with an asymmetric (non-)effect after positive funding. — [Memon et al. 2026](https://mail.scholarbro.com/p/241808-extreme-perpetual-futures-funding-and-subsequent-bitcoin-returns-intr)
- Taker imbalance reverses over 30 minutes and continues over 4–12h on Binance perps including SOL. The effect is a few basis points, smaller than fees. — [Kim & Hansen 2026](https://arxiv.org/html/2607.09426v2)
- Funding and basis largely reflect past returns (R² above 50%), and the funding-event edge (about 1.5 bp) is mostly eaten by costs of about 3 bp. — [He et al. 2023](https://arxiv.org/html/2212.06888v2)
- High carry predicts crashes. — [BIS WP 1087](https://bis.org/publ/work1087.htm)
- Liquidation bounces are partial and unreliable. — [The Block / K33](https://www.theblock.co/news/markets/2025-09-24-whats-next-after-cryptos-fourth-largest-long-liquidation-event-of-2025-372115), [Open-Alpha-Lab](https://github.com/Guillain-RDCDE/Open-Alpha-Lab/blob/main/studies/586-liquidation-cascade/docs/references.md)
- Short-horizon crypto price reversal by itself is weak or absent net of costs (independent study). — [Open-Alpha-Lab](https://github.com/Guillain-RDCDE/Open-Alpha-Lab/blob/main/studies/586-liquidation-cascade/docs/references.md)
- Option signals do not robustly predict hourly direction, and daily skew predictability faded after 2024. — [FRL 2026](https://www.sciencedirect.com/science/article/abs/pii/S1544612326013814), [SMU thesis](https://ink.library.smu.edu.sg/cgi/viewcontent.cgi?article=1885&context=etd_coll)

### Inferences
- **The signals are directionally consistent with the two strategy types.** Positioning extremes (funding, liquidations, OI flushes) are contrarian and suit mean reversion. Flow (taker imbalance) is momentum at multi-hour horizons and suits breakouts.
- A sensible systematic design:
  - Express each metric as a **trailing-window percentile or z-score** (Memon et al. use a 180-day rank; CryptoQuant uses a 365-day z-score) rather than a fixed absolute level. Funding regimes shift (the spread "narrowed considerably in 2022"; carry Sharpe turned negative in 2025).
  - Use these as **binary filters or position-size tilts** on trades that already have a price-based edge, never as standalone triggers, because the standalone effect sizes are close to round-trip costs.
- Overfitting risk is high. There are many candidate metrics and few independent extreme events (for example, about 28 large liquidation events in 9 months; funding deciles cluster in time). Use walk-forward tests and count events per filter.
- Data availability is a practical binding constraint. Binance long/short ratio history is short, liquidation streams are partial, and P/C history is short. Funding, OI (via aggregators) and taker volume (from aggTrades) are the most backtestable.
- Signal quality varies by asset. Most evidence is BTC-only. SOL appears only in Kim & Hansen. ETH and SOL funding extremes are untested.

### Gaps
- No study directly tests any of these metrics as filters on support/resistance (prior-day or prior-week level) double-bottom or breakout setups. The user's own backtest is needed.
- No net-of-cost OOS evidence was found for any positioning filter at 1–72h horizons.
- No ETH- or SOL-specific funding, liquidation or long/short evidence was found.
