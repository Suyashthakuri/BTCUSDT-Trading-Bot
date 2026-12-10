# Crowd sentiment (Fear & Greed, Twitter/X, Santiment/LunarCrush, Google Trends) as predictors of short-horizon BTC/ETH/SOL returns

Evidence-quality labels: [PR] = peer-reviewed journal; [WP] = working paper/preprint; [Thesis]; [Vendor] = data-vendor claim; [Blog] = practitioner/non-reviewed analysis. "IS" = in-sample only; "OOS" = out-of-sample test reported. Research cut-off: December 2026. Note: several sources (Springer FDT 2026, ScienceDirect 2026, Emerald) were paywalled/403 — details come from abstracts or search-result summaries and are flagged as such.

## Q1. How is the alternative.me Fear & Greed Index built, and does it predict returns?

### Takeaway
The FGI is a once-a-day, BTC-only composite that is ~50% price-derived (volatility + momentum/volume), so it is largely a lagging transform of recent price. The most rigorous recent test finds BTC returns Granger-cause the FGI, not the reverse, with no out-of-sample forecasting gain for daily returns; positive "predictive" findings come from small weekly/monthly samples, and the popular "buy extreme fear / sell extreme greed" story is driven by a handful of episodes and is not robust at short horizons.

### Cited Findings
- Construction (official page): 0 = Extreme Fear, 100 = Extreme Greed; computed "each day"; currently Bitcoin only (altcoin versions promised but not available). Components and weights: Volatility 25% (current volatility and max drawdowns vs 30/90-day averages; high vol = fear); Market momentum/volume 25% (vs 30/90-day averages; high buying volume in rising market = greed); Social media 15% (Twitter only: hashtag post counts and interaction speed/volume); Surveys 15% (weekly strawpoll.com polls of 2,000–3,000 votes — marked "currently paused"); Dominance 10% (rising BTC dominance = fear); Google Trends 10%. The page does not state the exact daily update time, category cutoffs, or how the paused survey weight is redistributed — [alternative.me](https://alternative.me/crypto/fear-and-greed-index/)
- [PR, 2026] "Do bitcoin returns move sentiment? Evidence from the crypto fear & greed index" (ScienceDirect, 2018–2025 daily, small VAR): FGI changes do not Granger-cause BTC returns and add no out-of-sample forecasting gain; causality runs from returns to sentiment; concludes FGI mostly reacts to prices and has limited value for predicting daily BTC returns (from abstract/search summary; full text 403) — [ScienceDirect](https://www.sciencedirect.com/science/article/pii/S305070062600006X)
- [PR, 2024] Cavalheiro, Vieira & Thue, Review of Behavioral Finance 16(5):819–835: weekly BTC/ETH, July 2022–June 2023 (≈50 observations); linear Granger tests say FGI "notably predicts" BTC and ETH returns, with a feedback loop; nonlinear Granger test finds no support; cointegration claimed. Sign of effect not stated in the abstract. IS only, very short sample — [Emerald](https://www.emerald.com/insight/content/doi/10.1108/rbf-08-2023-0224/full/html)
- [PR] An ARDL study on monthly 2016–2021 data reported a possible beneficial long-run effect of the index on BTC returns but weaker short-run predictive effect (search-summary level) — [ResearchGate](https://www.researchgate.net/publication/380864902_How_does_the_Bitcoin_Sentiment_Index_of_Fear_Greed_affect_Bitcoin_returns)
- [PR, 2026] "Fear, greed and bitcoin return distributions: evidence from digital asset market states" (Digital Finance, Springer; daily 2018–2026) tests whether FGI labelled states carry information about the conditional distribution of forward returns (incl. downside), not just means; results not accessible (paywall) — [Springer](https://link.springer.com/article/10.1007/s42521-026-00218-y)
- [Blog, 2026] Cyclesolved backtest, alternative.me FGI 2018-02-01 to 2026-09-22 (3,152 days) vs BTC closes:
  - Correlation of FGI *level* with forward BTC return: +0.085 (7d), +0.134 (30d), +0.216 (90d), −0.095 (365d) — i.e. mild *momentum*, not contrarian, under one year. Correlation of 1-day and 7-day FGI *changes* with forward returns ≈0 at all horizons (0.008–0.053).
  - 90-day forward returns by band, day-weighted vs episode-weighted: 0–19 band day mean +3.5% / median −2.6% (18 episodes, 11 positive); 80+ band day mean +63.1% / median +30.2% but only 7 episodes, 3 positive. F&G ≥80 mean collapses from +63.1% to +0.1% when the single largest episode (58% of days) is removed; F&G ≥90 goes from +95.4% to −5.9%.
  - Extreme greed rarely marks a durable top: F&G ≥80 episodes followed by no higher close within 365 days in only 2 of 7 episodes.
  - Extreme fear (≤10): 69 days / 11 episodes; 90-day forward positive in 8 of 11, episode mean +16.0%, median +9.7%. 67 of 69 such days were below the 200-day MA; all 80+ days were above it (regime confound).
  - No 1–3 day horizon results were published — [Cyclesolved](https://cyclesolved.com/learn/does-crypto-fear-and-greed-index-work/)
- [WP, 2026] CLEF 2026 FinMMEval system paper: a rule-based BTC vote from price trend + FGI (thresholds ~40/60) + momentum reported +22.82% vs −31.53% buy-and-hold over its (short) test window; authors suggest adding an MA trend filter as future work. Single-period, no cost/robustness detail — [arXiv 2607.12233](https://arxiv.org/html/2607.12233v1)
- [WP] FGI is used as one input in ML/LLM trading or forecasting systems (e.g. FGI + TA + ML for BTC direction; multi-scale TCN with 20/80 thresholds; multi-agent LLM trader), but none isolate FGI's marginal OOS contribution after costs — [arXiv 2410.14532](https://arxiv.org/pdf/2410.14532); [arXiv 2608.26174](https://arxiv.org/pdf/2608.26174); [arXiv 2510.08068](https://arxiv.org/pdf/2510.08068)

### Inferences
- Since 50% of the index is literally recent volatility/drawdown and momentum/volume, an extreme-fear reading on a 15m–1h system mostly re-encodes "price fell hard and vol is high" — information the strategy already has from bars. Expect little incremental short-horizon edge.
- Because the index is published once a day, intraday use requires lagging it to the publication timestamp (use the value known *before* each bar); naive daily joins risk look-ahead (see Q5).
- The best-supported use is as a slow regime label (fear ≈ below 200d MA, greed ≈ above), not a timing trigger. Any contrarian claim at extremes rests on ~10–20 independent episodes since 2018 — too few for statistical confidence.
- No evidence was found for ETH or SOL specifically using FGI (the index is BTC-only).

### Gaps
- No peer-reviewed study found testing FGI extremes at 1h–3d horizons, or with trading costs. Exact daily publication time (believed ~00:00 UTC) not confirmed on the official page.
- Full results of the 2026 Springer distribution paper and the 2026 ScienceDirect VAR paper could not be accessed.

## Q2. Twitter/X sentiment and tweet volume: returns, volatility, lead/lag, horizon

### Takeaway
The best-cited studies find tweet *volume/attention* predicts next-day *volatility and trading volume* more reliably than returns; Twitter sentiment shows at most weak daily return predictability for some coins, none at hourly frequency (Kraaijeveld & De Smedt), and a very short-lived (≤15-min) link on StockTwits that is too small to trade after costs (Guégan & Renault). Sign, where found, is mostly momentum-like (positive sentiment/attention → higher subsequent returns) at daily–weekly horizons, with reversal at longer horizons; much of the relationship is returns driving tweets.

### Cited Findings
- [PR, 2019] Shen, Urquhart & Wang, "Does Twitter predict Bitcoin?", Economics Letters 174:118–122: daily BTC tweet counts (bitinfocharts), Sept 2014–2017; tweet volume significantly drives next-day trading volume and realized volatility (linear and nonlinear Granger), but no significant evidence that tweets predict BTC returns. IS only — [Reading accepted manuscript](https://centaur.reading.ac.uk/80420/1/Twitter.Bitcoin.pdf); [RePEc](https://ideas.repec.org/a/eee/ecolet/v174y2019icp118-122.html)
- [PR, 2020] Kraaijeveld & De Smedt, J. Int. Financial Markets, Institutions & Money (doi 10.1016/j.intfin.2020.101188): nine large coins (BTC, ETH, XRP, BCH, EOS, LTC, ADA, XLM, TRX); Twitter sentiment shows predictive power for some coins' returns at daily frequency (reported for BTC, BCH, LTC; ADA cited in a secondary summary), while at the hourly interval no predictive power in either direction was observed — Twitter responds to price. The paper also uses bot detection and argues bots are a factor in crypto Twitter (details secondary) — [ResearchGate](https://www.researchgate.net/publication/339880446_The_predictive_power_of_public_Twitter_sentiment_for_forecasting_cryptocurrency_prices); [Edinburgh repository](https://www.research.ed.ac.uk/en/publications/the-predictive-power-of-public-twitter-sentiment-for-forecasting-/)
- [PR, 2021] Guégan & Renault, Finance Research Letters 38 (doi 10.1016/j.frl.2020.101494): ~1 million StockTwits messages; significant sentiment–BTC return link at intraday frequencies up to 15 minutes, which disappears at lower frequencies; concentrated in the 2017 bubble period; effect too small to earn economic profits — [IDEAS/RePEc](https://ideas.repec.org/a/eee/finlet/v38y2021ics1544612319314199.html); [HU Berlin DP](https://www.wiwi.hu-berlin.de/de/forschung/irtg/results/discussion-papers/discussion-papers-2017-1/irtg1792dp2019-016.pdf)
- [WP, 2024] Alizadeh et al. (arXiv 2411.05577): LLM-classified buy/not-buy signals from crypto influencers and news outlets on Twitter; for the three most-mentioned coins the 24h-aggregated signal Granger-causes prices with a lag of at least 6 hours; results vary by coin and period; IS Granger only, no OOS — [arXiv](https://arxiv.org/abs/2411.05577)
- [PR, 2025] "Wisdom of the crowd signals" (Electronic Markets, Springer): explicit crowd trading signals on social media significantly predict short-term crypto price moves, especially for lower-cap assets and those with recent negative returns (abstract-level; full text paywalled) — [Springer](https://link.springer.com/article/10.1007/s12525-025-00815-6)
- [WP/Thesis] Kürzinger dissertation (Düsseldorf) on social-media sentiment and intraday Bitcoin; a further study reports high-frequency tweet sentiment strongly associated with BTC returns and volatility — [Düsseldorf](https://docserv.uni-duesseldorf.de/servlets/DerivateServlet/Derivate-72975/Dissertation_Kuerzinger.pdf); [ResearchGate](https://www.researchgate.net/publication/353401947_Financial_Twitter_Sentiment_on_Bitcoin_Return_and_High-Frequency_Volatility)
- [Conference WP, 2023] StockTwits sentiment/attention positively related to intraday BTC return skewness; positive sentiment changes lower next-day realized volatility — [AFFI 2023](https://affi2023.eventsadmin.com/Papers/ViewContribution?cid=8133&h=CE9D71B036CDD1E448F0A430BEB03D7F)
- [Media report of academic studies] A Penn State study (Refinitiv MarketPsych data) found social-media sentiment significantly influences short-term crypto returns while news-media sentiment barely does; a Yale study found projects with more Twitter-bot posts have lower long-run returns, while engagement is most predictive short-term (reported via Blockworks; originals not retrieved) — [Blockworks](https://blockworks.com/news/crypto-prices-sentiment-news); [Blockworks](https://blockworks.com/news/crypto-twitter-bots-returns)
- [PR, 2021] Liu & Tsyvinski, "Risks and Returns of Cryptocurrency" (Review of Financial Studies; NBER w24877): investor-attention proxies (Google searches, Twitter post counts) positively predict BTC returns at 1–several-week horizons (momentum-like attention effect); a negative-attention proxy ("bitcoin hack" searches) predicts lower returns — [NBER](https://www.nber.org/papers/w24877)
- [Equities analogue, PR 2025] Yang, Financial Review: tweet sentiment creates intraday mispricing not fully absorbed intraday (stocks, not crypto) — [Wiley](https://onlinelibrary.wiley.com/doi/10.1111/fire.12406)

### Inferences
- For a 15m–1h system, Twitter/X sentiment is most defensible as a *volatility/attention* input (expect bigger moves after tweet-volume spikes — relevant to breakout follow-through and stop sizing), not as a directional signal.
- Directional effects that exist are fleeting (minutes) or slow (days–weeks) and in-sample; the one study that checked economic significance (Guégan & Renault) found no profit after realistic frictions.
- Most studies predate the 2023 X API shutdown/price change; reproducing them on current X data is harder and more bot-contaminated. Almost none cover SOL.

### Gaps
- No peer-reviewed OOS, after-cost test of Twitter/X sentiment for BTC/ETH/SOL at 1h–3d found. Kraaijeveld & De Smedt full-text numbers (sample period, coefficient signs) could not be extracted (PDF compressed). Penn State/Yale study authors and exact figures not verified.

## Q3. Santiment / LunarCrush social metrics: evidence and credibility

### Takeaway
There is no independent peer-reviewed or reproducible test of LunarCrush Galaxy Score/AltRank or Santiment social volume/weighted sentiment. Santiment's own framing is explicitly contrarian ("crowd FOMO = local top, crowd FUD = bounce"), supported by case studies, not systematic backtests; treat as vendor claims.

### Cited Findings
- [Vendor] Santiment repeatedly argues crowd price predictions point the "OPPOSITE likely path," e.g. a bull:bear comment ratio near 1.03 (June 2025, weakest since April) described as "typically a bullish sign"; Santiment says the approach works best as a filter alongside other indicators — [Bitget news](https://www.bitget.com/news/detail/12560605337139); [TradingView/NewsBTC](https://www.tradingview.com/news/newsbtc:d8723c9b2094b:0-bitcoin-90-000-predictions-surge-across-social-media-contrarian-signal/); [CaptainAltcoin](https://captainaltcoin.com/bitcoin-and-ethereum-crowd-sentiment-points-to-contrarian-opportunities/)
- [Blog] Claimed backtests (68% win rate for a BTC Santiment contrarian rule 2020–2025; 62% win rate/23.4% annualized attributed to Augmento) give no methodology and could not be traced to primary research — [The Ledger Mind](https://theledgermind.com/social-sentiment-crypto-trading/); [The Ledger Mind](https://theledgermind.com/social-sentiment-indicators-2026/)
- [Blog] One article explicitly states its historical "social chatter at multi-year lows" figures are selected price case studies, not a complete social-volume backtest — [CryptoLinks](https://cryptolinks.com/news/bitcoin-and-ethereum-social-chatter-hits-multi-year-lows)
- [Vendor] LunarCrush Galaxy Score: 0–100 blend of social activity, sentiment, engagement and *market performance*; AltRank ranks coins on social + market performance; LunarCrush states the aim is a leading indicator (aim, not validation). Third-party docs note they are indicators, not guarantees — [TradingView help](https://in.tradingview.com/support/solutions/43000739595-galaxy-score/); [LunarCrush blog](https://lunarcrush.com/blog/what-is-social-intelligence); [LunarCrush Medium](https://medium.com/lunarcrush/how-does-lunarcrush-help-you-understand-social-metrics-in-cryptocurrency-markets-102fd9c5cb6e)

### Inferences
- Galaxy Score and AltRank embed price performance, so any correlation with subsequent returns partly re-encodes momentum; they are also proprietary and methodologies change, making historical backtests vulnerable to revision/look-ahead.
- Santiment's contrarian thesis is consistent with academic "attention-driven overreaction then reversal" ideas, but its evidence is cherry-picked case studies (selection bias). If used, it must be tested on point-in-time Santiment API data with fixed rules.

### Gaps
- No independent study found on Santiment social dominance spikes, weighted sentiment, or LunarCrush metrics as return predictors at any horizon.

## Q4. Sentiment as regime filter vs direct signal; combining with technical setups; Google Trends

### Takeaway
No rigorous study tests "favour mean-reversion longs in fear, breakouts in greed" on intraday setups. Indirect evidence: FGI levels mostly proxy trend regime (fear ≈ below 200d MA), FGI level has mild positive (momentum) correlation with 7–90d returns, and attention (Google/Twitter volume) predicts volatility better than direction — suggesting sentiment is better used as a volatility/regime and risk-sizing filter than as an entry signal. Google Trends evidence is mixed and mostly runs returns → attention.

### Cited Findings
- FGI level vs forward BTC returns shows mild momentum (+0.085 at 7d to +0.216 at 90d), FGI extremes coincide almost perfectly with trend regime (67/69 F&G ≤10 days below 200d MA; all 80+ days above) — [Cyclesolved](https://cyclesolved.com/learn/does-crypto-fear-and-greed-index-work/)
- [WP] Combining FGI with price trend and momentum in a rule-based vote beat buy-and-hold in one short test window; authors propose adding MA trend filter — no costs/robustness — [arXiv 2607.12233](https://arxiv.org/html/2607.12233v1)
- [WP, 2024] FGI + technical indicators + ML for BTC direction (prediction accuracy study, not a cost-adjusted backtest) — [arXiv 2410.14532](https://arxiv.org/pdf/2410.14532)
- [WP, 2020] Pervaiz et al.: BTC implied volatility at 5-minute horizon "modestly predictable"; lagged price/vol and Google Trends contribute, "with markets responding often several hours later" — [arXiv 2010.15611](https://arxiv.org/abs/2010.15611)
- Google Trends: Urquhart (2018) found BTC volatility, volume and returns drive later Google searches; a weekly 2013–2017 study found search frequency leads positive returns and volume; another finds search volume mainly affects volatility, not mean returns; time-varying Granger work finds returns strongly affect attention while attention only occasionally affects returns; recent thesis evidence finds the attention–return link for BTC/ETH has weakened — [arXiv 2106.07104](https://arxiv.org/abs/2106.07104); [Southampton](https://eprints.soton.ac.uk/417756/1/attention_bitcoin_3.pdf); [Financial Innovation](https://link.springer.com/doi/10.1186/s40854-018-0119-8); [Essex thesis 2026](https://repository.essex.ac.uk/44058/1/OnculOral_Meryem_PhD_Thesis_2026.pdf)
- Tweet volume predicts next-day realized volatility and volume (Shen et al. 2019) — [Reading](https://centaur.reading.ac.uk/80420/1/Twitter.Bitcoin.pdf)
- Crowd signals predict more strongly after recent negative returns and for small caps (Electronic Markets 2025) — [Springer](https://link.springer.com/article/10.1007/s12525-025-00815-6)

### Inferences
- Practical, testable filters for the user's strategies (hypotheses, not validated results): (a) use FGI only as a slow regime label, lagged one publication; compare W-bottom long expectancy in FGI<25 vs other states and breakout expectancy in FGI>60 vs other — expect any difference to mostly duplicate a 200d-MA/trend filter, so test FGI *after* controlling for trend; (b) use tweet/social-volume spikes as a volatility flag (widen stops, require breakout confirmation, or avoid fading) rather than a direction flag; (c) Santiment-style "crowd extremely bullish" as a veto on fresh breakout longs is plausible but untested.
- With ~10–20 independent fear/greed episodes since 2018, any FGI regime filter will have huge sampling error; use walk-forward and report per-regime trade counts.

### Gaps
- No study found testing sentiment filters on double-bottom/top or N-day-high breakout setups, on perpetual futures, or with funding/fees included.

## Q5. Known pitfalls

### Takeaway
Main pitfalls: reverse causality (sentiment largely follows price), timestamp/look-ahead in daily indices, bot/promotional contamination of social data, tiny effective sample of extreme episodes, vendor-data revisions and survivorship, and in-sample Granger tests mistaken for tradable edges.

### Cited Findings
- Reverse causality: BTC returns lead FGI, not vice versa, and no OOS gain — [ScienceDirect 2026](https://www.sciencedirect.com/science/article/pii/S305070062600006X); hourly Twitter sentiment responds to price — [Kraaijeveld & De Smedt 2020](https://www.researchgate.net/publication/339880446_The_predictive_power_of_public_Twitter_sentiment_for_forecasting_cryptocurrency_prices); returns drive Google attention — [arXiv 2106.07104](https://arxiv.org/abs/2106.07104)
- Construction circularity: FGI is 50% volatility + momentum/volume — [alternative.me](https://alternative.me/crypto/fear-and-greed-index/)
- Episode concentration / data snooping: F&G ≥80 90d mean +63.1% → +0.1% after removing one episode; day-count vs episode-count gives opposite conclusions — [Cyclesolved](https://cyclesolved.com/learn/does-crypto-fear-and-greed-index-work/)
- Bots/manipulation: Mirtaheri et al. (USC ISI) found significant bot presence during pump attempts and most highly active crypto-tweet users were bots; Nizzoli et al. (AAAI ICWSM 2020) found >56% of Twitter accounts sharing Telegram/Discord invite links were bots or suspended, and pump-and-dump channels received ~93% of invite links broadcast by bots — [arXiv 1902.03110](https://arxiv.org/pdf/1902.03110); [arXiv 2001.10289](https://arxiv.org/pdf/2001.10289); Twitter attention linked to pre-event abnormal returns in pump-and-dumps — [arXiv 2306.02148](https://arxiv.org/abs/2306.02148)
- Effects concentrated in bubble periods and too small to trade after costs — [Guégan & Renault 2021](https://ideas.repec.org/a/eee/finlet/v38y2021ics1544612319314199.html)
- Granger/VAR tests are in-sample and do not establish OOS forecast value — [arXiv 2411.05577](https://arxiv.org/abs/2411.05577)
- FGI survey component paused and weight redistribution undocumented (methodology drift) — [alternative.me](https://alternative.me/crypto/fear-and-greed-index/)

### Inferences
- When backtesting FGI on 1h bars, align each value to its actual publication time (and treat historic API values as possibly revised); never use day-D's value on day-D bars before it was published.
- Survivorship: studies of "top N coins" by current cap and vendor histories of delisted coins bias results; SOL-specific social history is short (since 2020) and contaminated by memecoin/bot activity.
- Multiple testing: trying many thresholds (20/25/80/90), lookbacks and coins on a handful of episodes almost guarantees spurious "edges"; pre-register thresholds and use walk-forward.

### Gaps
- No quantitative estimate found of bot share in BTC/ETH/SOL sentiment feeds post-2023 or of how vendor de-botting changes signal quality. No Kaiko/Glassnode/Coin Metrics/Amberdata study on social sentiment predictiveness was found in this search.
