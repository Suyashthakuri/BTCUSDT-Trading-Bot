# Cut slow trades, follow fear, fade crowds

Your own backtests on 1,128 Strategy 1 trades (2021-2026) give clear answers to both questions. Fear & Greed works as a trend label, not a contrarian buy signal. **Skipping W-bottom longs when yesterday's Fear & Greed was 25 or lower, and M-top shorts when it was 75 or higher, raised profit factor from 1.10 to 1.26 and total R from +81 to +164, and cut maximum drawdown from -75R to -42R.** It also made every year from 2021 to 2026 positive. A contrarian filter on Binance top-trader positioning helps too: skip the trade when top-trader accounts lean the same way as the trade relative to their own 30-day norm. With both filters, PF rose to about 1.4 and drawdown fell to about -40R, but the trade count dropped by half. On exits, the only family that beats the 72h hold is an early "not working" time stop: **exit at 12h if the trade is below 0R, otherwise hold to 72h (PF 1.16, +113R, drawdown -53R).** Every profit target, measured-move target and tight trailing stop lost money because it cut off the few large winners that pay for the strategy. Twitter/X sentiment cannot be backtested at retail cost, and the literature gives no reason to expect a directional edge from it, so ignore it. All of these results come from many variants tested on the same trades, with filters chosen after looking at the data, so treat them as hypotheses that have passed a first screen, not as proven edges. With Fear & Greed at 5 (extreme fear) on 9-10 December 2026, the regime filter would currently block every Strategy 1 long, while shorts at previous-day and previous-week highs stay allowed.

## Early time stops beat the 72h hold; targets and tight trails destroy the edge

Strategy 1 has a thin, positively skewed payoff. On the baseline, **31% of trades win, the average win is +2.48R, the average loss is -0.99R, and expectancy is about +0.07R per trade after 0.1% round-trip costs** ([own backtests](own_backtests.md)). This shape decides which exits can work. Van Tharp's R-multiple framework holds that low-win-rate systems live on their right tail ([Tharp material](https://www.scribd.com/document/500899652/Expectancy)). Practitioner tests show that exits which raise the win rate, such as trailing stops, breakeven moves and partial profits, often cut net profit, in one case by half ([MQL5](https://www.mql5.com/en/blogs/post/782899)). Your 34-variant exit study confirms this almost exactly, as the table below shows (own backtest; same entries and initial stop; one trade per coin, with the coin freed when the trade exits).

| Exit family | Best variant | PF | Total R | Max DD | Verdict |
|---|---|---|---|---|---|
| Hold 72h (current) | — | 1.10 | +81 | -75 | Baseline |
| Longer holds | 120h | 1.08 | +62 | -106 | Worse, deeper DD |
| Fixed R targets | 8R (rarely hit) | 1.09 | +73 | -67 | 2R/3R lose money (PF 0.96-0.97) |
| Structure targets | Previous-day opposite level | 1.01 | +7 | -106 | Measured move: PF 0.86, -85R |
| Breakeven | After +2R | 1.10 | +72 | -84 | Neutral |
| ATR trailing | 12x 15m ATR | 1.10 | +70 | -52 | Only very wide trails break even; 3x loses -73R |
| Partial profits | Half at previous-day level | 1.07 | +50 | -83 | Caps the tail |
| **Time stop** | **12h < 0R, else 72h** | **1.16** | **+113** | **-53** | **Only family that improves** |
| Time stop | 24h < +0.5R, else 72h | 1.15 | +101 | -65 | Same plateau |
| Time stop | 6h < 0R | 1.11 | +77 | -43 | Same plateau, lowest DD |

The time stop works for a reason the evidence review predicted before the test was run. Losers make up about 69% of trades, so shaving the average loser from -1.0R to -0.8R adds more expectancy than the whole current edge ([mean-reversion exit notes, inference](https://www.oreilly.com/library/view/mechanical-trading-systems/9780471730972/chapter04-sec001.html)). The data matches: under the 12h rule the average loss shrinks to -0.80R while the average win rises to +2.69R. The win rate falls to 26%, which does not matter. Three features of the result make it more credible than the other 33 variants. First, it sits on a plateau: 6h, 12h and 24h all match or beat the baseline. Second, it improves both halves of the sample (2021-23: +44R vs +20R; 2024-26: +69R vs +61R). Third, it was proposed on theoretical grounds before testing, not discovered by a grid search.

The breakeven result also matches outside evidence. A 1,622-trade multi-market test found that breakeven stops left PF equal or lower in all 12 runs, because the R saved on losers is offset by the R cut from winners ([MQL5 breakeven study](https://www.mql5.com/en/blogs/post/783337)). With winners averaging about 2.5R, breakeven would only pay if more than about 71% of trades that return to entry would have gone on to the full stop. That bar is rarely met.

One input from the literature should be overridden. Weak vendor data says liquidation-driven drops retrace about half within 24-48h ([OneBulleX](https://www.onebullex.com/explore/crypto-liquidations-7)), which would argue for taking profit within a day or two. Your data says the opposite: a 24h hold earns only PF 1.02. **Winners keep extending past a day, so the 72h ceiling should stay in place, with the time stop applied only to trades that have not started working.**

Two cautions apply. First, a tilt toward ever-shorter time stops does not hold up. The 6h stop has the best drawdown but earned only +25R in 2024-26 compared with +53R in 2021-23. The 12h and 24h variants are equivalent within noise, so pick one and do not tune between them. Second, the baseline here frees the coin when the trade exits (1,128 trades, PF 1.10). The live desk blocks the coin for 72h (875 trades, PF 1.13). Part of the time-stop gain comes from re-arming the coin sooner, so the desk has to adopt the "free on exit" rule for live results to match the backtest.

## Fear & Greed measures trend; fading extreme fear lost 82R

The most important sentiment finding contradicts folklore. On Strategy 1's selected trades, **longs taken in extreme fear (F&G 0-25) averaged -0.25R over 325 trades (-82R in total), while shorts taken in extreme fear averaged +0.29R (+56R)**. Longs did best in greed (+0.24R, +68R) ([own backtests](own_backtests.md)). Buying double bottoms at the prior-day or prior-week low while the crowd is terrified means fighting a downtrend, and over a 72h horizon the downtrend usually wins.

The literature explains why. The alternative.me index is about **50% price-derived**: volatility is 25% of it and momentum/volume another 25% ([alternative.me](https://alternative.me/crypto/fear-and-greed-index/)). A 2026 VAR study found that BTC returns Granger-cause the index, not the reverse, and that the index adds no out-of-sample gain for forecasting daily returns ([ScienceDirect 2026](https://www.sciencedirect.com/science/article/pii/S305070062600006X)). An 8-year backtest found that the index *level* correlates positively with forward BTC returns at 7-90 days, which is momentum, not contrarian behaviour. In the same test, **67 of the 69 days with F&G at 10 or below were below the 200-day moving average** ([Cyclesolved](https://cyclesolved.com/learn/does-crypto-fear-and-greed-index-work/)). The index is therefore a compressed trend-regime label, and your strategy already loses when it fades strong trends. The popular "buy extreme fear" result holds only at 90-day horizons (8 of 11 extreme-fear episodes were positive 90 days later, per the same source). That is a different trade from a 72h level bounce.

The simple untuned rule, fixed at the conventional 25/75 cut-offs before testing, produced these results:

| Exit | Filter | Trades | PF | Total R | R/trade | Max DD | Worst year |
|---|---|---|---|---|---|---|---|
| Hold 72h | none | 1,127 | 1.10 | +81 | +0.07 | -75 | -32 (2021) |
| Hold 72h | F&G regime only | 940 | 1.26 | **+164** | +0.17 | -42 | +3 (2021) |
| Hold 72h | top-trader z only | 746 | 1.24 | +119 | +0.16 | -52 | -18 (2021) |
| Hold 72h | both | 573 | 1.41 | +149 | +0.26 | -41 | +7 (2021) |
| Time stop 12h<0R | both | 591 | 1.41 | +138 | +0.23 | -39 | +9 (2021) |
| Time stop 24h<+0.5R | both | 591 | 1.42 | +140 | +0.24 | **-33** | +9 (2021) |

Two honest qualifications follow. First, almost all of the F&G gain comes from blocking longs in fear. The other half of the rule, which blocks shorts in extreme greed, removed trades that averaged +0.11R in your data. It is kept only for symmetry, and removing it now would be another post-hoc choice. Second, the evidence rests on about **10-20 independent extreme-fear and extreme-greed episodes since 2018** ([Cyclesolved](https://cyclesolved.com/learn/does-crypto-fear-and-greed-index-work/)). The 325 losing longs are therefore far fewer independent observations than they look. The index also covers BTC only, yet it is applied to ETH and SOL. A useful robustness check, which has not yet been run, is to replace F&G with a daily 200-day moving average or a trend-sign filter. If that filter captures the same gain, it is the sturdier rule: it is defined per coin, has no publication-time risk, and does not depend on a third-party index whose survey weight is currently paused.

Adding F&G as ML features instead of a rule *lowered* performance (PF 1.13 vs 1.16 base), and adding all sentiment features together collapsed PF to 1.04. **Weak features dilute the model, while a single hard regime rule does not**, so keep sentiment out of the model and use it as a gate.

## Top-trader crowding is contrarian, but the literature cannot vouch for it

The second robust pattern comes from Binance's own positioning data. Across all 4,150 confirmed at-level setups, expectancy falls steadily as top-trader *accounts* lean toward your trade relative to their 30-day norm. By quintile of side-aligned 30-day z-score, from "crowd most against me" to "most with me", mean R was **+0.52, +0.27, +0.10, -0.17, -0.27** (Spearman -0.12). The global account ratio shows the same slope (+0.31 to -0.17), and the ML-selected subset repeats it ([own backtests](own_backtests.md)). The top-trader *position* ratio and the taker buy/sell ratio show no consistent pattern. Binance defines "top traders" as the top 20% of users by margin balance ([Binance docs](https://developers.binance.com/docs/derivatives/usds-margined-futures/market-data/rest-api/Top-Long-Short-Account-Ratio)).

This is the weakest-supported recommendation from outside evidence. The research found **no academic or rigorous vendor study of Binance's long/short or top-trader ratios as return predictors at all**. The "retail ratio is contrarian" idea is practitioner lore ([CoinStats](https://coinstats.app/derivatives/long-short-ratio/)). The mechanism is still coherent. When accounts pile into the same side as a level fade, the reversal has less fuel and the trade is more likely to be stopped out by a cascade. The fact that taker flow shows no pattern also fits the literature: taker imbalance continues over 4-12h but is worth only a few basis points, below fees ([Kim & Hansen 2026](https://arxiv.org/html/2607.09426v2)).

The filter's *marginal* value on top of F&G is unstable. Adding it to the F&G rule lowered total R from +164 to +149 and left drawdown flat (-42 to -41). It also gave up R in 2024 (+23 vs +52) and 2025 (+14 vs +28), while helping in 2022 and 2026. Its value is a higher PF per trade at the cost of 40% of the trades. In addition, ETH and SOL positioning history only starts in December 2021, so the 2021 column rests on BTC alone. Retraining Strategy 1's model with positioning features gave PF 1.22, but against run-to-run noise of ±0.03 PF that is not clearly better than the simple rule, and it adds a retraining step. Use the rule.

Funding is the gap in your own tests. The literature's best-supported mean-reversion filter is **extreme negative funding: BTC averaged +0.506% over the next 24h after bottom-decile funding**, which survived false-discovery-rate adjustment, while extreme positive funding had no comparable effect ([Memon et al. 2026](https://mail.scholarbro.com/p/241808-extreme-perpetual-futures-funding-and-subsequent-bitcoin-returns-intr)). The source is a low-tier journal, however. Funding also largely restates past returns (time-series R² above 50%) ([He et al.](https://arxiv.org/html/2212.06888v2)), and high carry predicts crash risk over longer horizons ([BIS WP 1087](https://bis.org/publ/work1087.htm)). Funding history is free and goes back to listing, so it is the cheapest next test. It is not yet a desk rule. Liquidation spikes and OI flushes have plausible theory behind them but only vendor-grade evidence. K33 found sub-par 30-day returns after the largest liquidation events, with only about a quarter of them marking local bottoms ([The Block](https://www.theblock.co/news/markets/2025-09-24-whats-next-after-cryptos-fourth-largest-long-liquidation-event-of-2025-372115)). Binance's free liquidation stream sends at most one order per symbol per second, so it is only a sample ([Binance docs](https://developers.binance.com/docs/derivatives/usds-margined-futures/websocket-market-streams/Liquidation-Order-Streams)).

## Twitter/X sentiment is expensive, contaminated and directionless at your horizon

Every relevant study points to ignoring social sentiment as a directional input. Tweet volume predicts next-day *volatility and trading volume* but not BTC returns ([Shen, Urquhart & Wang 2019](https://centaur.reading.ac.uk/80420/1/Twitter.Bitcoin.pdf)). Twitter sentiment shows **no predictive power at the hourly interval** for nine large coins, because Twitter responds to price ([Kraaijeveld & De Smedt 2020](https://www.researchgate.net/publication/339880446_The_predictive_power_of_public_Twitter_sentiment_for_forecasting_cryptocurrency_prices)). The one study that checked economic significance found that a sentiment-return link lasting 15 minutes or less disappeared after realistic frictions ([Guégan & Renault 2021](https://ideas.repec.org/a/eee/finlet/v38y2021ics1544612319314199.html)). Bots dominate the most active crypto accounts ([Mirtaheri et al.](https://arxiv.org/pdf/1902.03110)). Vendor scores such as LunarCrush's Galaxy Score blend in price performance, so they partly re-encode momentum ([TradingView](https://in.tradingview.com/support/solutions/43000739595-galaxy-score/)). Santiment's contrarian claims rest on hand-picked case studies, not systematic backtests.

Cost seals it. X now charges **$0.005 per post read with a 3M-read monthly cap** ([X API pricing](https://docs.x.com/x-api/getting-started/pricing)). Reading the full cap would cost about $15,000 a month, and the legacy $200 Basic tier is closed to new signups. The only defensible future test is LunarCrush Light at **$90/month, with history since 2020** ([LunarCrush pricing](https://lunarcrush.com/pricing)), used as a volatility/attention flag rather than a direction signal. It belongs at the bottom of the queue.

### Data sources and costs

| Input | Source | History for backtest | Cost | Use |
|---|---|---|---|---|
| Top-trader / global L/S, OI, taker ratio (5m) | data.binance.vision `metrics` files | BTC 2020-09, ETH/SOL 2021-12 | Free | Backtest |
| Same, live | Binance `/futures/data/*` REST | **30 days only** | Free | Live z-score; record locally every day |
| Funding, premium, klines incl. taker-buy volume | Binance REST + bulk files | Since listing | Free | Next test (funding) |
| Fear & Greed | api.alternative.me/fng/?limit=0 | 2018-02 onward, daily | Free (attribution) | Live regime filter, lagged one day |
| Aggregated liquidations / OI | CoinGlass | 15m capped at 90-180 days | $29-79/mo | Record forward only |
| Social metrics | LunarCrush Light / Santiment Pro | Since 2020 / full | $90 / $49 per mo (real-time Santiment $249) | Optional later test |
| X posts | X API | Pay per use | $0.005/post | Ignore |
| Options IV (DVOL) | Deribit public API | BTC/ETH, no SOL | Free | Sizing context only |

Sources for the table: [Binance docs](https://developers.binance.com/docs/derivatives/usds-margined-futures/market-data/rest-api/Long-Short-Ratio), [binance-public-data](https://github.com/binance/binance-public-data), [alternative.me](https://alternative.me/crypto/fear-and-greed-index/), [CoinGlass pricing](https://www.coinglass.com/pricing), [Santiment pricing](https://app.santiment.net/pricing), [Deribit docs](https://docs.deribit.com/api-reference/market-data/public-get_volatility_index_data). Everything the recommended rules need is free. The Coinbase premium, put/call ratio and options skew have no rigorous short-horizon evidence, and hourly option signals do not predict direction ([FRL 2026](https://www.sciencedirect.com/science/article/abs/pii/S1544612326013814)), so leave them out.

## Overfitting is the main risk, so validate forward before trusting the numbers

The numbers above are best-case estimates. Thirty-four exit variants and two families of sentiment filter were scored on the same 2021-26 trades, and the filters were chosen after looking at bucket results. Exit-parameter grids are a known source of backtest overfitting ([Carr & López de Prado](https://www.arxiv.org/pdf/1408.1159)). Two things work in the rules' favour: the thresholds were not tuned (z = 0, F&G = 25/75), and the direction held across both sample halves and across the full and ML-selected sets. Run-to-run noise of ±0.03 PF means the time stop's gain (1.10 to 1.16) is only about two noise widths.

Forward data will take time to be decisive. On the baseline payoff, per-trade dispersion is at least about 1.6R (my estimate from the win/loss mix). With roughly 100 filtered trades a year, a year of paper trading can expose a broken rule but cannot confirm a +0.1R improvement. So run the old and new rules side by side, log every blocked trade's hypothetical outcome, and set a kill criterion in advance rather than waiting for statistical proof.

Strategy 2 has no own-data sentiment test at all, and **`breakout_model.joblib` must not be retrained or given new features**. Any Strategy 2 change can only be an external filter or warning applied after the model's signal. The literature suggests checking a different direction for Strategy 2 than for Strategy 1. Breakouts are momentum trades: taker imbalance continues over 4-12h on Binance perps including SOL ([Kim & Hansen 2026](https://arxiv.org/html/2607.09426v2)), and F&G behaves as a momentum label. The hypotheses to test are therefore whether breakouts *aligned* with the F&G regime and with taker flow do better, and whether breakouts into extreme crowding or falling OI (short squeezes) fade sooner. None of these is evidenced. Run the same quintile bucket analysis on Strategy 2's historical trades before any warning becomes a hard filter.

## What to change in the desk

| Rank | Change | Strategy | Status | Rule as tested |
|---|---|---|---|---|
| 1 | Fear & Greed regime filter | S1 | Go live, with shadow log | Use yesterday's F&G print (value published around 00:00 UTC, never the same day's). Block longs if it is 25 or lower; block shorts if it is 75 or higher. Do not re-tune the 25/75 cut-offs. |
| 2 | Time-stop exit replaces the pure 72h hold | S1 | Go live, with shadow log | At 12h after entry, exit at market if the trade is below 0R; otherwise hold to 72h with the same initial stop. Free the coin on exit. The 24h / +0.5R variant is an equivalent alternative: pick one and do not tune. |
| 3 | Top-trader account-ratio z-score filter | S1 | Paper-trade 3-6 months, then decide | Take the 30-day z-score of log(top-trader account L/S), aligned to the trade side. Skip the trade if z > 0 (top-trader accounts lean the same way as the trade). Record the ratios locally every day, because the API keeps only 30 days. |
| 4 | Funding-extreme test (negative funding supports longs) | S1 | Backtest next, with free data | Use a trailing 180-day percentile. Control for the prior move. |
| 5 | Positioning, F&G and taker-flow warnings | S2 | Log-only warnings; never retrain `breakout_model.joblib` | Run the bucket analysis on S2's trades first. |
| — | Ignore | Both | — | Twitter/X sentiment, top-trader *position* ratio, taker ratio for S1, Coinbase premium, put/call ratio, options skew, F&G as an ML feature, any profit target, breakeven stop, tight trailing stop, holds longer than 72h. |

Monitor these live:

- **Blocked and time-stopped trades.** For every blocked trade, track its hypothetical R. For every time-stopped trade, track what it would have made at 72h.
- **Kept vs blocked expectancy.** Track the rolling mean R of kept trades against blocked trades, per filter. Pre-register a review if, after about 50 blocked trades, the blocked trades out-earn the kept ones.
- **Data freshness.** Check that the F&G value in use is yesterday's, and that the positioning history has the full 30 days needed for the z-score.

**Current state, 10 December 2026:** F&G is 5 (extreme fear), so rule 1 blocks every Strategy 1 long. W-bottom setups at previous-day and previous-week lows should not be traded, while M-top shorts at previous-day and previous-week highs remain allowed. Strategy 2 is unaffected apart from logged warnings.

## Conclusion

The strategy's profits come from a minority of long runs. The two improvements that survived testing both protect that minority instead of harvesting gains early: they skip setups that fight the prevailing trend and crowd, and they cut trades that have gone nowhere by 12h. The main reframing is that "sentiment" in this desk is useful mainly as a trend and crowding regime classifier. Fear & Greed's value is almost entirely its price content, so a per-coin trend filter may replace it outright. If it does, the desk ends up depending on no third-party sentiment data at all.

What remains unknown is whether the effects persist. The F&G evidence rests on a couple of dozen market regimes. The top-trader ratio has no outside validation. Strategy 2 has not been tested at all. The right posture is to adopt the two simplest rules, shadow everything else, start archiving Binance positioning data today, and let 2027's out-of-sample trades decide what stays.
