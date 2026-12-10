# Own backtests on the trader's data (Strategy 1, W/M mean reversion) — run 10 Dec 2026

Data: Binance USDT-M futures 1m klines resampled to 15m (BTC, ETH, SOL), data.binance.vision 5m `metrics` (BTC from 2020-09, ETH/SOL from 2021-12), alternative.me Fear & Greed daily history (2018-02 to 2026-12-09, fetched via api.alternative.me/fng/?limit=0).
Trades: Strategy 1's walk-forward-selected trades 2021-2026 (ML score >= yearly threshold, confirmed neckline entry, at previous-day/week level), 1,967 candidates; one trade per coin at a time (coin is free again when the trade actually exits, so baseline here = 1,128 trades, PF 1.10, +81R vs. the desk's published 875 trades / PF 1.13, which blocks the coin for 72h). Costs 0.1% per round trip. Stop checked before targets inside a bar; gaps through stop fill at open. R = initial risk.
Scripts: C:\Users\AceKhandThakuri\AppData\Local\Temp\claude\s\373206665544\scratchpad\ mr_exits.py, mr_sentiment.py, mr_sent_rules.py, mr_combo.py.

## 1. Exit rules (same entries, same initial stop)

| Exit rule | Trades | Win | PF | Avg win / loss | Total R | Max DD | Avg hold h | 2021-23 R | 2024-26 R |
|---|---|---|---|---|---|---|---|---|---|
| Hold 72h (current) | 1128 | 31% | 1.10 | +2.48 / -0.99 | +81 | -75 | 39 | +20 | +61 |
| Hold 24h | 1328 | 41% | 1.02 | +1.26 / -0.87 | +12 | -55 | 18 | +11 | 0 |
| Hold 48h | 1222 | 36% | 1.08 | | +59 | -77 | 30 | -17 | +75 |
| Hold 120h | 1018 | 24% | 1.08 | +3.43 / -1.02 | +62 | -106 | 54 | -32 | +94 |
| Hold 7d | 938 | 22% | 1.08 | | +57 | -98 | 65 | -25 | +82 |
| Target 2R | 1223 | 37% | 0.96 | | -29 | -76 | 27 | -40 | +11 |
| Target 3R | 1173 | 33% | 0.97 | | -25 | -68 | 33 | -32 | +7 |
| Target 5R | 1142 | 31% | 1.06 | | +43 | -76 | 37 | -4 | +47 |
| Target 8R | 1129 | 31% | 1.09 | | +73 | -67 | 39 | +19 | +55 |
| Target = previous-day opposite level | 1237 | 40% | 1.01 | +1.54 / -1.01 | +7 | -106 | 27 | -36 | +43 |
| Target = previous-week opposite level | 1178 | 33% | 0.98 | | -13 | -89 | 34 | -26 | +13 |
| Target = measured move (neck + height) | 1440 | 58% | 0.86 | +0.62 / -1.00 | -85 | -93 | 13 | -46 | -40 |
| Target = 2x measured move | 1291 | 44% | 0.98 | | -16 | -76 | 22 | -34 | +18 |
| Breakeven after +1R | 1215 | 34% | 1.09 | +1.60 / -0.77 | +55 | -59 | 31 | -12 | +67 |
| Breakeven after +2R | 1149 | 32% | 1.10 | | +72 | -84 | 37 | +7 | +65 |
| ATR trail 3x (15m ATR) | 1589 | 33% | 0.83 | | -73 | -79 | 5 | -42 | -31 |
| ATR trail 5x | 1421 | 35% | 1.00 | | +1 | -52 | 13 | -21 | +22 |
| ATR trail 8x | 1288 | 35% | 1.02 | | +14 | -63 | 23 | -19 | +33 |
| ATR trail 12x | 1186 | 29% | 1.10 | +2.24 / -0.84 | +70 | -52 | 32 | +5 | +66 |
| ATR trail 5x after +1R | 1302 | 44% | 0.91 | | -62 | -88 | 22 | -43 | -19 |
| ATR trail 8x after +2R | 1185 | 36% | 1.01 | | +11 | -69 | 34 | -9 | +20 |
| 4h swing-low trail after +1R | 1323 | 46% | 0.88 | | -84 | -99 | 20 | -48 | -36 |
| 12h swing-low trail after +1R | 1270 | 39% | 1.01 | | +4 | -47 | 27 | +3 | +1 |
| **Time stop: exit at 12h if below 0R, else hold 72h** | 1187 | 26% | **1.16** | +2.69 / -0.80 | **+113** | **-53** | 32 | +44 | +69 |
| **Time stop: exit at 24h if below +0.5R, else hold 72h** | 1195 | 33% | **1.15** | +2.03 / -0.87 | +101 | -65 | 31 | +22 | +79 |
| Time stop: exit at 6h if below 0R | 1266 | 22% | 1.11 | +2.73 / -0.68 | +77 | -43 | 27 | +53 | +25 |
| Half at 2R, rest 72h | 1128 | 37% | 1.04 | | +29 | -76 | 39 | -9 | +38 |
| Half at previous-day level, rest 72h | 1128 | 36% | 1.07 | | +50 | -83 | 39 | 0 | +50 |
| 7 days max, ATR 8x trail after +2R | 1112 | 33% | 0.96 | | -27 | -83 | 42 | -43 | +16 |

Yearly R, hold 72h: 2021 -32, 2022 +19, 2023 +33, 2024 +55, 2025 +24, 2026 -18. Time stop 12h: -18, +24, +38, +66, +27, -25. Time stop 24h/+0.5R: -35, +31, +27, +60, +12, +8.

Findings: every target (2R, 3R, opposite level, measured move) and every tight trail cuts the few large winners that pay for the strategy, and loses money. Breakeven stops are neutral. Holding longer than 72h does not help. Only "time stops" (cut trades that have not started working after 6-24h) improve on the 72h hold, and they do so across neighbouring settings (6h, 12h, 24h all >= baseline, i.e. a plateau not a spike) and in both halves of the sample. 34 exit variants were tested on the same trades, so some of the improvement is likely selection luck.

## 2. Sentiment and positioning

Inputs at the entry candle close: Fear & Greed (yesterday's daily print, to avoid look-ahead); Binance global long/short account ratio, top-trader account ratio, top-trader position ratio, taker buy/sell ratio (1h average) — as log level, 30-day z-score, 24h change. Side-aligned: for a short, "crowd long" is mapped to "crowd short" for a long; F&G mapped to 100 - F&G for shorts.

Bucket analysis (mean net R per trade, 72h exit; ALL 4,150 confirmed at-level setups 2021+): accounts leaning *with* the trade vs their 30-day norm = worse. Top-trader account ratio z-score quintiles (Q1 = crowd most against my trade ... Q5 = most with it): +0.52, +0.27, +0.10, -0.17, -0.27 R (Spearman -0.12); global account ratio z: +0.31, +0.33, +0.04, -0.08, -0.17. Same direction in the ML-selected trades (top-trader z: +0.19, +0.45, +0.13, -0.24, -0.17). Top-trader *position* ratio and taker ratio: no consistent pattern.

Fear & Greed on selected trades, by side (mean R, count, total R):
- Extreme fear (0-25): longs -0.25R (325 trades, -82R total); shorts +0.29R (195, +56R)
- Fear (26-45): longs +0.12 (+33R); shorts +0.10 (+18R)
- Neutral: longs 0.00; shorts +0.29 (+32R)
- Greed (56-75): longs +0.24 (+68R); shorts -0.01
- Extreme greed: longs 0.00 (72); shorts +0.11 (118)
→ Fear & Greed behaves as a momentum / trend-regime label, not contrarian: longs bought at the lows *in extreme fear* lost; shorts in extreme fear made money. Consistent with the literature that the index mostly restates recent price trend.

Walk-forward ML retrain (same LightGBM, threshold top 20%, one trade per coin with 72h block; base re-run = PF 1.16, +92R, DD -74 — note ±0.03 PF run-to-run noise vs the stored 1.13):
- + positioning features: PF 1.22, +123R, DD -55, by year -10, +20, +59, +52, -9, +10
- + Fear & Greed features: PF 1.13, +77R, DD -55 (worse)
- + all sentiment features: PF 1.04, +24R (worse) → adding many weak features to the model hurts; simple rules are more robust here.

Simple untuned rules (z-score threshold 0, F&G zone 25 fixed in advance), on selected trades, one trade per coin:

| Exit | Filter | Trades | Win | PF | Total R | Max DD | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Hold 72h | none (current) | 1127 | 31% | 1.10 | +81 | -75 | -32 | +19 | +33 | +56 | +24 | -19 |
| Hold 72h | skip if top-trader accounts lean my way (z30 > 0) | 746 | 33% | 1.24 | +119 | -52 | -18 | +35 | +28 | +35 | +15 | +24 |
| Hold 72h | skip longs in extreme fear / shorts in extreme greed | 940 | 33% | 1.26 | +164 | -42 | +3 | +38 | +33 | +52 | +28 | +10 |
| Hold 72h | both filters | 573 | 35% | 1.41 | +149 | -41 | +7 | +48 | +28 | +23 | +14 | +29 |
| Time stop 12h<0R | none | 1186 | 26% | 1.16 | +113 | -53 | -18 | +24 | +38 | +66 | +28 | -25 |
| Time stop 12h<0R | both filters | 591 | 29% | 1.41 | +138 | -39 | +9 | +46 | +32 | +22 | +10 | +19 |
| Time stop 24h<+0.5R | both filters | 591 | 36% | 1.42 | +140 | -33 | +9 | +45 | +28 | +18 | +10 | +31 |

Interpretation: both filters improve every exit variant and every year turns positive with both; the time stop adds little once the filters are on. Caveats: (1) the filters were chosen after looking at bucket results on the same 2021-26 data (not a clean out-of-sample test) — although thresholds were not tuned and the direction is consistent across both samples; (2) extreme-fear/greed periods are few independent episodes (~10-20 since 2018), so the F&G rule rests on a small number of regimes; (3) ETH/SOL positioning history starts Dec 2021; (4) the live Binance API keeps only 30 days of these ratios — enough for a 30-day z-score live; (5) ~40-50% fewer trades.
Current state (10 Dec 2026): F&G = 5 (extreme fear) → the F&G rule would block all Strategy 1 longs now, shorts at previous-day/week highs allowed.
Twitter/X sentiment could not be backtested: no affordable history (X API pay-per-use ~$0.005 per post read; LunarCrush from $90/month has history since 2020 — could be tested later).
