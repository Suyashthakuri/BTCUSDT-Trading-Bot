# Crypto sentiment & positioning data sources for a retail Python BTC/ETH/SOL Binance-perp strategy (15m-1h bars), as of Dec 2026

Research date: 2026-12-10. Prices and limits come from vendor pages fetched on that date unless a line says otherwise. Anything marked UNVERIFIED comes from prior knowledge or secondary sources and should be checked before relying on it.

## Which inputs can be obtained free with enough history (2020-2026) to backtest at hourly or 15m resolution?

### Takeaway
At 15m to 1h resolution with multi-year history, the free inputs are all Binance-native: klines (which include taker-buy volume), mark/index/premium-index klines (basis/premium), funding history, and the data.binance.vision daily "metrics" files (5-minute OI, top-trader and global long/short ratios, taker long/short volume ratio). You can also build a Coinbase premium yourself from free candles, and Deribit's DVOL implied-vol index is free (resolutions 1s/1m/1h/12h/1D). The Fear & Greed indexes are free but daily only. Free social sentiment with intraday history basically does not exist in 2026: Santiment's free tier is lagged and history-limited, pytrends is dead, and X has no free tier.

### Cited Findings

**Binance futures REST (/futures/data/*) - free, but only 30 days of history**
- `GET /futures/data/globalLongShortAccountRatio`, `/futures/data/openInterestHist` and `/futures/data/basis` accept periods 5m, 15m, 30m, 1h, 2h, 4h, 6h, 12h (plus 1d). Limit is max 500 (default 30). The docs say "Only the data of the latest 30 days is available." IP limit is 1000 requests/5min and IP weight is 0. openInterestHist omits periods with no trades — [Binance USDⓈ-M market data docs](https://developers.binance.com/docs/derivatives/usds-margined-futures/market-data/rest-api/Long-Short-Ratio)
- The top-trader endpoints (`/futures/data/topLongShortPositionRatio` and `/futures/data/topLongShortAccountRatio`) also keep only the latest 30 days. "Top trader" means the top 20% of users by margin balance. The positions version measures share of positions, the accounts version share of accounts — [Binance Top Trader L/S (Positions)](https://developers.binance.com/docs/derivatives/usds-margined-futures/market-data/rest-api/Top-Trader-Long-Short-Ratio); [Top Trader L/S (Accounts)](https://developers.binance.com/docs/derivatives/usds-margined-futures/market-data/rest-api/Top-Long-Short-Account-Ratio)
- Klines (`/fapi/v1/klines`), `markPriceKlines`, `indexPriceKlines` and `premiumIndexKlines`: max 1500 rows per call. Weight is 1/2/5/10 by limit band — [Binance docs](https://developers.binance.com/docs/derivatives/usds-margined-futures/market-data/rest-api/Long-Short-Ratio)
- `GET /fapi/v1/fundingRate` has its own limit of 500/5min/IP, shared with `/fapi/v1/fundingInfo`. The docs text on the >200 rule reads "100/5min/IP if limit > 200". `/fapi/v1/openInterest` returns current OI only (weight 1) — same source
- `aggTrades` via REST covers only the past 48 hours when queried by time (window under 1h if both times are sent). `historicalTrades` covers the last month and needs an API key — same source

**data.binance.vision bulk files - free, multi-year**
- The `data/futures/um/daily/` folder currently has exactly 9 data types: aggTrades, bookDepth, bookTicker, indexPriceKlines, klines, markPriceKlines, metrics, premiumIndexKlines, trades. No `liquidationSnapshot` folder appears in the UM daily listing as of 2026-12-10 — [data.binance.vision S3 listing](https://s3-ap-northeast-1.amazonaws.com/data.binance.vision?delimiter=/&prefix=data/futures/um/daily/)
- `metrics` CSV header: `create_time, symbol, sum_open_interest, sum_open_interest_value, count_toptrader_long_short_ratio, sum_toptrader_long_short_ratio, count_long_short_ratio, sum_taker_long_short_vol_ratio`. A user in the same issue asked about getting full OI history because the files are coarser than live feeds — [binance-public-data issue #211](https://github.com/binance/binance-public-data/issues/211)
- Futures klines CSV includes quote asset volume and taker buy quote asset volume. Taker buy/sell imbalance can therefore be computed for the full history of any perp at any kline interval — [binance-public-data README](https://github.com/binance/binance-public-data)
- Daily files appear the day after the data date. Monthly files appear on the first Monday of the month. Each zip has a `.CHECKSUM` (sha256). SPOT data from 2025-01-01 uses microsecond timestamps. The README does not state the unit for futures; example timestamps are 13-digit ms — [binance-public-data README](https://github.com/binance/binance-public-data)

**Liquidations**
- Live: the `<symbol>@forceOrder` and `!forceOrder@arr` websocket streams push only the latest liquidation per symbol within each 1000 ms window, and nothing if none occurred. The stream is a sample, not a full tape — [Binance Liquidation Order Streams](https://developers.binance.com/docs/derivatives/usds-margined-futures/websocket-market-streams/Liquidation-Order-Streams); [All-market stream](https://developers.binance.com/docs/derivatives/usds-margined-futures/websocket-market-streams/All-Market-Liquidation-Order-Streams)
- A Binance WebSocket change notice lists forceOrder streams among those that must migrate to new URLs, with legacy URLs retired after 2026-04-23 — [Binance Important WebSocket Change Notice](https://developers.binance.com/docs/derivatives/usds-margined-futures/websocket-market-streams/Important-WebSocket-Change-Notice)

**Fear & Greed**
- alternative.me: `GET https://api.alternative.me/fng/?limit=0` returns full history. Parameters are `format=json|csv` and `date_format=us|cn|kr|world`; the default is a unix timestamp string. `time_until_update` is returned only when limit=1. The index is daily. Rate limit and history start are not stated on the page. Terms: attribution required next to displayed data; commercial use allowed with attribution; no impersonation or confusable service — [alternative.me F&G](https://alternative.me/crypto/fear-and-greed-index/)
- CoinMarketCap: `/v3/fear-and-greed/latest` (cache 5 min) and `/v3/fear-and-greed/historical` (cache 15 s per the docs). A third-party copy of the docs says historical values are recorded at 12am UTC. Practical cadence is daily — [CMC global-metrics API reference](https://coinmarketcap.com/api/documentation/pro-api-reference/global-metrics); [CMC F&G chart](https://coinmarketcap.com/charts/fear-and-greed-index/)

**Options IV / skew**
- Deribit `public/get_volatility_index_data` (DVOL) is free and public. Parameters: `currency` (BTC, ETH, USDC, USDT, EURR), `start_timestamp`/`end_timestamp` in ms, and `resolution` in {1, 60, 3600, 43200, 1D}. It returns OHLC candles plus a `continuation` cursor. The docs text says `vix_resolution` but the schema says `resolution`. There is no SOL DVOL — [Deribit docs](https://docs.deribit.com/api-reference/market-data/public-get_volatility_index_data)
- The live channel `deribit_volatility_index.{index_name}` streams the value — [Deribit subscription docs](https://docs.deribit.com/subscriptions/market-data/deribit_volatility_indexindex_name)

### Inferences
- **Best free 15m/1h stack for 2020-2026:**
  - Binance klines (taker buy ratio)
  - premiumIndexKlines (perp premium)
  - fundingRate history
  - metrics files (OI, top-trader L/S, global L/S, taker vol ratio), resampled from 5m to 15m/1h
  - Coinbase-minus-Binance premium computed from Coinbase Exchange BTC-USD candles vs Binance BTCUSDT spot. Watch the USD vs USDT basis; ideally adjust for USDT/USD.
  - DVOL for BTC/ETH.
- **Gotchas with the metrics files:**
  - `create_time` is a UTC string marking the end of the 5-min snapshot window. Align it to bar close, or lag by one bar, to avoid look-ahead.
  - Metrics files do not start in 2020 for all symbols. UNVERIFIED from prior knowledge: BTCUSDT metrics start around late 2021, so check the earliest file per symbol (BTCUSDT, ETHUSDT, SOLUSDT).
  - Some days have missing rows or gaps; reindex and forward-fill carefully.
- **Historical liquidations:** UNVERIFIED from prior knowledge, not confirmed in this session: data.binance.vision once offered `liquidationSnapshot` files for UM/CM futures. They covered roughly 2020/2021 to about mid-2024, then stopped being published. The current listing shows no such folder. Free multi-year liquidation history at 15m therefore effectively requires self-recording forceOrder going forward, which is sampled anyway, or paying CoinGlass.
- **F&G timing:** treat a daily value as known only after publication (around 00:00 UTC, per the CMC note above). Shift it by one day, or apply it from the 00:00 UTC bar onward. Never use the value on bars of the same calendar date before publication.
- **Funding:** fundingRate history goes back to each perp's listing (BTCUSDT since 2019, SOLUSDT since about 2020). This is UNVERIFIED in this session but widely known. Funding timestamps are settlement times, 00/08/16 UTC, although some symbols moved to 4h intervals. Use `fundingInfo` to check the current interval.

### Gaps
- Exact first date of `metrics` files per symbol, and whether columns were added over time — not confirmed.
- Exact stop date of `liquidationSnapshot` files — not confirmed from an official source; the only cited evidence is that the folder no longer appears in the listing.
- alternative.me rate limit and exact update time of day — not stated on the page. Its history start (Feb 2018) is from prior knowledge and UNVERIFIED.
- Deribit DVOL max points per request and history start (DVOL launched around March 2021, UNVERIFIED).
- Not researched: Coinbase candles endpoint limits (Coinbase Exchange `/products/{id}/candles`, 300 rows/request — UNVERIFIED) and the Reddit API.

## Which inputs are only available live or require payment, and what do they cost per month?

### Takeaway
Social sentiment and aggregated cross-exchange positioning/liquidation history are mostly paid:
- LunarCrush starts at $90/mo, with history since 2020.
- Santiment Pro is $49/mo, and real-time API needs Max at $249/mo.
- CoinGlass costs $29-$699/mo, but intraday history is capped (for example 15m covers 90-180 days on lower tiers).
- CryptoQuant Professional is about $99-109/mo.
- Glassnode API is an add-on to Professional, roughly $999/mo plus credits.
- X API is pay-per-use: $0.005 per post read, capped at 3M reads/mo. That makes building your own historical tweet-sentiment archive costly and impractical for retail.

### Cited Findings

**X (Twitter) API**
- Pricing is now pay-per-use with no subscriptions. Credits are bought in the Developer Console. Reads cost $0.005 per post and $0.010 per user. Counts cost $0.005 per request (Recent) and $0.010 per request (All). Usage is capped at 3 million post reads per billing cycle; above that requires Enterprise. Resources are deduplicated within a 24h UTC window — [docs.x.com pricing](https://docs.x.com/x-api/getting-started/pricing)
- The pay-per-use launch was around Feb 6-9, 2026. Legacy Basic ($200/mo) is closed to new signups. Secondary sources report legacy Basic subscribers were auto-migrated from June 2026 and Pro ($5,000/mo) deprecated in Aug 2026; these are UNCONFIRMED and sources conflict — [Gigazine](https://gigazine.net/gsc_news/en/20260209-x-api-pay-per-use); [Open Terms Archive](https://opentermsarchive.org/en/memos/x-replaces-its-dollar200-entry-level-api-plan-with-a-pay-per-use-model/); [wearefounders](https://wearefounders.uk/post/the-x-api-price-hike-a-blow-to-indie-hackers); [TechCrunch Oct 2025](https://techcrunch.com/2025/10/21/x-is-testing-a-pay-per-use-pricing-model-for-its-api/)

**LunarCrush**
- Light: $90/mo ($72/mo annual), 2,000 requests/day, 10/min.
- Medium: $300/mo, 20k/day, 100/min.
- Heavy: $900/mo, 100k/day, 500/min.
- Enterprise: custom.
- Historical social data since 2020 is included in all plans. Commercial use is allowed within plan limits. Payments are non-refundable. A 429 over the limit is not billed.
- [LunarCrush pricing](https://lunarcrush.com/pricing)

**Santiment (Sanbase/SanAPI)**
- Free: 30-day data lag (the most recent 30 days are hidden). The chart history limit appears to be 2 years, but the layout was unclear.
- Pro: $49/mo ($529/yr), full historical and present-day data.
- Max: $249/mo ($2,700/yr), the lowest tier with "real-time API, no restrictions or time-lag".
- API call limits per plan are not listed on the pricing page.
- [Santiment pricing](https://app.santiment.net/pricing)

**CoinGlass API**
- Hobbyist: $29/mo, 80+ endpoints, 30 req/min, personal use.
- Startup: $79/mo, 130+ endpoints, 80/min, personal use.
- Standard: $299/mo, 150+ endpoints, 300/min, commercial use.
- Professional: $699/mo, 160+ endpoints, 1,200/min, commercial use.
- Enterprise: custom.
- All tiers update ≤1 min. Intraday history is capped by tier: 1m: 6-12 days; 5m: 30-60 days; 15m: 90-180 days; 30m: 90-360 days; 1h: 180-720 days; 1d: all-time. The mapping of caps to tiers was unclear on the page.
- [CoinGlass pricing](https://www.coinglass.com/pricing)
- CoinGlass also has a liquidation-order websocket — [CoinGlass WS docs](https://docs.coinglass.com/reference/ws-liquidation-order)

**CryptoQuant**
- Free Basic tier: 10k monthly credits.
- Advanced: $29-39/mo, API covers market data only.
- Professional: $99/mo annual or $109/mo monthly. Includes the on-chain API at daily resolution, 500k credits/mo and 120 req/min.
- Figures come from a search summary of [CryptoQuant pricing](https://cryptoquant.com/pricing) and [CryptoQuant plans & limits](https://docs.cryptoquant.com/guides/plans-and-limits). They were not read directly from the page; verify them.

**Glassnode**
- API access is an optional add-on for Professional plan subscribers, priced via sales. It uses metered data credits (1 credit per BTC call, 2 per altcoin call).
- Professional pricing is reported as $999/mo annual on comparedge and CoinGlass. A CryptoQuant comparison page says $584/mo. This conflict is UNRESOLVED.
- Sources: [Glassnode API key docs](https://docs.glassnode.com/basic-api/api-key); [Glassnode pricing](https://studio.glassnode.com/pricing?billingCycle=yearly); [comparedge](https://comparedge.com/tools/glassnode/pricing); [CryptoQuant vs Glassnode](https://cryptoquant.com/alternatives/cryptoquant-vs-glassnode)

**CryptoPanic**
- Free developer API: 5 req/s, unlimited requests, no metadata. Pro membership adds metadata. Enterprise: 10 req/s.
- The page is undated; 2026 currency is unconfirmed. The news feed has vote-based sentiment.
- [CryptoPanic API](https://cryptopanic.com/developers/api/about)

**Google Trends**
- pytrends' repo was archived (read-only) on 2025-04-17; the last release was April 2023, and users report 429s.
- Google's official Trends API alpha (announced July 2025) is application-gated, with no GA date or public pricing.
- [dev.to](https://dev.to/esteban_ortega/pytrends-is-dead-heres-how-to-get-google-trends-data-in-2026-1a18); [apiserpent](https://apiserpent.com/blog/pytrends-dead-google-trends-data-2026)

**Amberdata**
- Offers derivatives analytics endpoints for volatility index, vol-of-vol and VRP, plus a long/short-ratio data dictionary with topTraderPositions and topTraderAccounts.
- Pricing was not found.
- [Amberdata volatility index](https://docs.amberdata.io/docs/analytics/derivatives/volatility-index); [Amberdata long/short ratio](https://docs.amberdata.io/data-dictionary/market/longshort-ratio)

### Inferences
- **For a retail trader, the practical paid add-ons are:**
  - CoinGlass Hobbyist/Startup ($29-79/mo) for aggregated OI, funding and liquidations. Intraday history is short, so you would need to record data forward to build a 15m archive.
  - Santiment Pro ($49/mo) for historical social volume/sentiment. Real-time requires Max ($249/mo).
  - LunarCrush Light ($90/mo) for social metrics since 2020.
- **X API backtest cost:** fetching 3M posts/month costs about $15,000/mo (3,000,000 × $0.005). Counts endpoints ($0.005-0.010 per request) are a cheaper proxy for tweet-volume features. Full-archive counts at hourly granularity for a few cashtags would cost only a few dollars, if full-archive counts are allowed on pay-per-use; that is UNVERIFIED.
- **Look-ahead and revision risks:**
  - Santiment's free 30-day lag makes it unusable live.
  - Social metrics (LunarCrush "Galaxy Score", Santiment sentiment) can be recomputed or backfilled as the models change, so point-in-time correctness is not guaranteed. Record live values yourself to verify.
  - On-chain metrics (Glassnode/CryptoQuant) are revised as entity clustering is updated.
- **Only practical live, or needing you to record forward:**
  - Binance /futures/data/* beyond 30 days, unless you use the metrics files.
  - forceOrder liquidations.
  - Stocktwits.
  - Reddit.

### Gaps
- **Stocktwits API status in 2026:** not found. Prior knowledge (UNVERIFIED) is that new API registrations were closed several years ago.
- **Reddit API:** pricing/terms for 2026 not researched. Prior knowledge (UNVERIFIED): free tier of about 100 QPM for non-commercial OAuth use, commercial use paid, and Pushshift-style history no longer publicly available.
- **Laevitas:** pricing and API terms not found in this session.
- **Amberdata:** pricing not found.
- **Paid Coinbase premium indexes** (CryptoQuant/CoinGlass): not researched in detail. CoinGlass publishes a Coinbase Premium Index (UNVERIFIED tier).
- **X API:** whether pay-per-use includes full-archive search and filtered stream, and the rate limits — not on the pricing page.
- **CoinMarketCap F&G:** which CMC plan (free Basic vs paid) includes `/v3/fear-and-greed/historical`, and how far back history goes — not confirmed.
- **Fetch dates:** all prices were fetched 2026-12-10 and can change. The CryptoQuant and Glassnode figures are from search summaries, not direct page reads.
