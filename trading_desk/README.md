# Trading Desk for VS Code (BTC, ETH, SOL)

One script watches eight coins and runs a live dashboard you open inside VS Code: BTC, ETH and SOL get all three parts (ranges, Strategy 1, Strategy 2); BNB, XRP, DOGE, LINK and AVAX get Strategy 2 only.
- **Ranges:** the range model defines the active range and alerts you when it breaks.
- **Strategy 1 · Mean reversion:** a W or M at the previous-day or previous-week level, filtered by its own ML model and four rules (one of them uses the 7-day value area).
- **Strategy 2 · Breakout:** the ML breakout model plus four filters (one of them uses yesterday's value area) tells you when to take a trade. It gives you the entry, the stop, an hourly trailing stop and a 24h check, and tells you when the trade is closed.

Both strategies use the "recommended" rule set from 10 Dec 2026 and the two value-area rules, with every filter on, and since 11 Dec 2026 "option C": Strategy 2 also runs on BNB, XRP, DOGE, LINK and AVAX. Strategy 2 takes each coin's top 20% of model scores (top 15% before 11 Dec). In the Jul 2021–Nov 2026 backtest that gave about 7.0 trades a week, a combined profit factor of 1.93 and an average month of +7.8%, worst month −15.2% (3 coins at top 15%: 2.7 a week, 2.45, +5.9%, −6.9%). See [The rules in use](#the-rules-in-use-since-10-dec-2026).

## Set up (once)
1. Install **Python 3.11–3.14** (python.org, and tick "Add to PATH"; tested on 3.14) and **VS Code** with the **Python** extension.
2. In VS Code, use **File → Open Folder** to open this `trading_desk` folder. The two tasks below only appear when it's the folder you opened.
3. Run **Terminal → Run Task → "Install trading desk packages"**. The model needs `scikit-learn==1.9.1` exactly, so keep that version.

## Start it
1. Run **Terminal → Run Task → "Start trading desk"**. You can also type `python desk.py` in the terminal.
2. Open the dashboard inside VS Code: press **Ctrl+Shift+P**, choose **Simple Browser: Show**, and enter `http://localhost:8765`.
   - You can drag that tab beside your code, or open the same address in Chrome.
3. Keep the terminal running. It checks every 15 minutes, runs the models at each hour close, and the dashboard refreshes by itself.

Options:
- `python desk.py --coins BTCUSDT ETHUSDT` watches only those coins.
- `--zone-alerts` also alerts when price touches the buy or sell zone.
- `--port 8800` uses a different dashboard port.

**Telegram (optional):** every alert also goes to your phone: entries (with a chart), stop moves, the 12h and 24h checks, exits, and skipped setups.
1. In Telegram, message **@BotFather**, send `/newbot`, and follow the steps. It gives you a token like `123456789:AA...`.
2. Open your new bot and send it any message, such as "hi". A bot can't message you until you have messaged it first.
3. In a browser, open `https://api.telegram.org/bot<TOKEN>/getUpdates`, replacing `<TOKEN>` with your token. Find `"chat":{"id":` and copy the number after it. That's your chat ID. If the page shows `"result":[]`, send the bot another message and reload.
4. In PowerShell, run `setx TELEGRAM_TOKEN "<token>"` and `setx TELEGRAM_CHAT_ID "<chat id>"`. Each should reply `SUCCESS: Specified value was saved.`
5. **Close VS Code completely and reopen it.** A new terminal tab is not enough: VS Code only picks up the new settings when it restarts.
6. Test it with `python desk.py --test-telegram`. When it works, start the desk as usual; its first line says `Telegram alerts: ON`.

Keep the token out of files, chats and screenshots; anyone who has it can send messages as your bot. If it ever leaks, send `/revoke` to @BotFather to get a new one.

## The three things the desk shows
1. **Range** (range model): a range is established, with buy and sell zones.
2. **Strategy 1 · Mean reversion** (W/M at the previous-day or previous-week level): experimental, paper-trade first.
3. **Strategy 2 · Breakout** (breakout model): the tested strategy.

## What the alerts mean
| Alert | What to do |
|---|---|
| **STRATEGY 1 · TAKE MEAN-REVERSION LONG/SHORT** | A W at the previous-day or previous-week low (an M at the high for a short) just closed through its neckline, and the model scored it in its top 20%. It also passed the three filters: the pattern is more than 2.5 ATR deep, top-trader accounts are not already leaning the same way (z below 0.5), and the entry is not beyond the 7-day value area (a long not above its high, a short not below its low). Enter at market. The stop shown is just beyond the two lows; it is fixed, so never move it. There is no target. **12h check:** at the time shown, if price is still on the losing side of the entry, close at market (the desk alerts you). Otherwise close at market at the 72-hour time if the stop isn't hit. Use 0.25% risk, and paper-trade it first. |
| **STRATEGY 1 · SKIPPED LONG/SHORT** | A setup scored well enough, but a filter blocked it: the pattern is shallow (2.5 ATR or less), the crowd is already in (top-trader accounts lean the same way, z 0.5 or more), or the entry is beyond the 7-day value area (a long above its high, a short below its low). Nothing to do. |
| **STRATEGY 1 · MEAN-REVERSION TRADE CLOSED** | The stop was hit, the 12h check failed, or 72 hours passed. The alert gives the result in R. |
| **STRATEGY 2 · TAKE BREAKOUT LONG/SHORT** | Enter at market. Place the stop shown, which is 1.5 × ATR away. There is no fixed target. **24h check:** at the time shown, if the trade is not at least +0.5R (the alert gives the price), close at market; the desk alerts you. |
| **STRATEGY 2 · SKIPPED BREAKOUT LONG/SHORT** | A breakout scored in the coin's top 20%, but a filter blocked it: the coin moved 10% or more against the trade over 30 days, or price hasn't closed outside yesterday's value area (longs need a close above its high, shorts a close below its low). Nothing to do. |
| **STRATEGY 2 · MOVE STOP** (alert, at most once an hour) | Move your exchange stop to the new level. It trails 5 × ATR behind the best price. There is no take-profit: the trailing stop is the exit. |
| **STRATEGY 2 · BREAKOUT TRADE CLOSED** | The stop was hit, the 24h check failed, or 72 hours passed. The alert gives the result in R. |
| **RANGE DEFINED** | You can fade the buy or sell zones, but only with order-flow confirmation. Stops go 25% of the width outside the range. |
| **BREAKOUT of the range** | Treat it as a possible false break. If price closes back inside, it failed. |
| Caution: breaks a strong range | A breakout signal fired out of a range the model rated strong. These mostly failed in testing. Skip or take half size. |

**Sizing (since 11 Dec 2026):** every TAKE alert gives the coin quantity, rounded down to Binance's order step, so that hitting the stop loses about **$1,000** before fees (1R = $1,000) on a full-size Strategy 2 trade. Every +1R is then about +$1,000. Strategy 1 trades get a quarter of that (about $250 per 1R), and a Strategy 2 trade opened while other trades in the same direction are open gets a split share, as in the backtest. MOVE STOP and CLOSED alerts also give the dollar amount. To change the amount, start the desk with `--usd-per-r 500` (for example). Leverage only sets the margin you post: the loss at the stop is set by the quantity and the stop. The desk never places orders.

## Volume profile (on the chart)
The chart can draw a volume profile, like TradingView's. Use the buttons above the chart:
- **VPVR:** one profile for the part of the chart you're looking at, drawn on the right. It updates as you scroll or zoom.
- **Daily VP:** one profile per UTC day, drawn inside that day, plus dotted lines for naked POCs. A UTC day starts at 11:00 Sydney in summer and 10:00 in winter.
- **VP off:** hides it.
- The **rows** menu sets the detail: 24, 48 or 96 rows.

How to read it:
- **Rows:** the green part of each row is taker buying and the red part taker selling. Brighter rows are the value area, where 70% of the volume traded.
- **POC** (solid white line): the price with the most volume. **VAH / VAL** (dashed lines): the top and bottom of the value area.
- **Naked POC:** a past day's POC that price hasn't traded through since.
- **Hover** over the chart to see a row's volume and its share of taker buys.
- **The Volume profile card** lists the VAL / POC / VAH for:
  - the visible chart
  - today so far
  - yesterday
  - the last 7 days

  It also says whether price is above, inside or below yesterday's and the 7-day value area, and lists the nearest naked POCs.

Notes:
- **Data:** it's built from Binance futures 1-minute bars covering the last 8 UTC days. desk.py fetches them while the dashboard is open, and when a signal needs a value-area check. Each bar's volume is spread evenly over the rows its high–low range covers.
- **Versus TradingView:** levels can differ a little because of different data and row boundaries. They match best on BINANCE:BTCUSDT.P (or ETHUSDT.P, SOLUSDT.P) with the same number of rows.
- **Two rules use it** (since 10 Dec 2026), computed in desk.py with the same method (`vp_lib.py`):
  - **Strategy 2** takes a breakout only once price has closed outside yesterday's value area. Yesterday means the previous UTC day, with a 24-row profile: the card's "Yesterday" row.
  - **Strategy 1** skips longs above, and shorts below, the value area of the 7 full UTC days before today. Its card shows those levels. The "Last 7 days" row on the Volume profile card is a rolling 7 × 24 hours, so it can differ.
  - If the desk can't get the bars, the rule is off and the alert says so.
- **The "80% rule" was tested and has no edge here:** after price re-entered yesterday's value area, it reached the other side 40–54% of the time (same day to 24 hours), and reached it before a stop no more often than a random entry would (42% against 43%). Trading it lost money (profit factor 0.76–0.97). Using the far edge or the POC as a profit target also did worse than the current exits.

## The rules in use (since 10 Dec 2026)
Both strategies run the "recommended" rule set from the 10 Dec 2026 research, plus the two value-area rules added the same day. The ML models are unchanged; the rules decide which of their signals to take and when to get out.

**Option C (since 11 Dec 2026), for more trades without loosening any filter:** Strategy 2 also runs on BNB, XRP, DOGE, LINK and AVAX, with the same model, rules and threshold method (`BO_THR` and `ALL_COINS` in `desk.py`). Later the same day the score cut was lowered from the top 15% to the top 20% on all 8 coins, for about 7 trades a week. Strategy 1 and the range model stay on BTC, ETH and SOL (`S1_COINS`). Option B (Fear & Greed and volatility filters off: `FNG_GATE` in `mr_lib.py`, `BO_VOL_GATE` / `BO_FNG_GATE` in `desk.py`) ran for part of 11 Dec and was reverted; all three switches are `True` again.

| Jul 2021–Nov 2026 backtest (S1 at 0.25% risk, S2 at 1%) | 3 coins, top 15% (10 Dec 2026) | 8 coins, top 15% (11 Dec) | **8 coins, top 20% (current)** |
|---|---|---|---|
| Trades a week | 2.7 (S1 1.1, S2 1.6) | 5.8 (S1 1.1, S2 4.7) | **7.0 (S1 1.1, S2 5.9)** |
| Profit factor, combined / S1 / S2 | 2.45 / 2.21 / 2.59 | 2.01 / 2.21 / 1.97 | **1.93 / 2.21 / 1.89** |
| Average month (2021–24 / 2025–26) | +5.9% (+5.1% / +7.5%) | +7.2% (+6.4% / +8.6%) | **+7.8% (+6.5% / +10.2%)** |
| Median month | +3.6% | +5.7% | **+5.6%** |
| Worst month / worst drawdown | −6.9% / −9.6% | −14.2% / −14.2% | **−15.2% / −15.6%** |
| Months in profit | 74% | 74% | **68%** |
| 2026 to 6 Dec | 113 trades, +83.5% | 275 trades, +111.5% | **321 trades, +164.2%** |

Option B (Fear & Greed and volatility filters off, 3 coins; reverted): 5.05 a week, profit factor 1.85, +6.7% a month, worst month −13.5%.

- Strategy 2 profit factor by coin at top 20% (all filters on): ETH 3.09, SOL 2.46, BTC 1.93, DOGE 1.68, XRP 1.65, LINK 1.64, BNB 1.59, AVAX 1.56 (at top 15%: ETH 3.53, SOL 2.49, BTC 1.96, DOGE 1.91, LINK 1.88, AVAX 1.83, BNB 1.50, XRP 1.41). The breakout model was trained on BTC/ETH/SOL only, so the new coins were scored out of sample; their thresholds use the same rule (top 20%: BNB 0.286, XRP 0.283, DOGE 0.288, LINK 0.278, AVAX 0.280). Strategy 1 is not run on the new coins (profit factor 1.0–1.45 there). XRP was weak in 2021–24 (PF 0.90) and BNB in 2021–24 (1.25).
- Bad months are about twice as deep as with three coins, likely because the new coins tend to move with BTC, so their losing trades bunch together (not measured separately).
- The filters were tuned on the same data, so expect less live.

The table below is the 3-coin history:

| Both strategies together, Jul 2021–Nov 2026 backtest (S1 at 0.25% risk, S2 at 1%) | Old rules | Recommended rules | Current: recommended + value-area rules |
|---|---|---|---|
| Trades a week | 5.5 | 3.1 | 2.7 |
| Profit factor | 1.56 | 2.22 | 2.44 |
| Average month | +5.0% | +5.8% | +5.9% |
| Median month | +3.4% | +3.3% | +3.5% |
| Worst month | −14.6% | −8.3% | −6.9% |
| Worst drawdown | −23.6% | −12.9% | −10.5% |
| Months in profit | | 71% | 74% |

- **What the value-area rules changed:** a higher profit factor, a smaller worst month and drawdown, and about the same profit with fewer trades. They don't add profit; they cut trades that did worse.
- **2026 so far (to 6 Dec) with the current rules:** 113 trades (40 Strategy 1, 73 Strategy 2), about 2.3 a week. Profit factor 2.92, +137.5R, or +83.5% of the account before compounding. The recommended rules without the value-area rules made a little more in 2026: 129 trades, +145.5R, +90.2%.
- **Be careful with these numbers:** the filters and thresholds were chosen after looking at the same 2021–26 data, so expect less live. A cluster of big winners in August 2026 lifts every version. Funding payments are not included.
- **Market on 10–11 Dec 2026:** after a 30–35% fall in a month, Fear & Greed (5) blocked all longs and volatility (1.6–2.5 × normal) blocked Strategy 2 breakouts on BTC, ETH, SOL and BNB. Option C adds coins, not looser filters, so a market like that still gives few trades.
- The old files are kept in `..\backups\trading_desk_2026-12-10_before_new_rules\`. Full research notes: `..\research_notes\ML upgrades for both strategies\own_model_experiments.md`.

## How good Strategy 2 is (breakout)
**Rules:**
- **Entry:** a 1h close beyond the 24h, 3-day, 7-day, previous-day, previous-week or Asia high/low.
- **Model score:** must be in the coin's top 20%. The thresholds are BTC 0.283, ETH 0.287, SOL 0.276, BNB 0.286, XRP 0.283, DOGE 0.288, LINK 0.278, AVAX 0.280 (top 15% until 11 Dec 2026); the model file's own thresholds (top 7%) are no longer used.
- **Filters**, both must pass:
  - **Trend:** skip if the coin has moved 10% or more against the trade over the last 30 days.
  - **Volatility:** skip if hourly ATR as a % of price is 1.2 × or more its median over the previous 90 days.
  - **Fear & Greed:** no longs below 35, no shorts above 65 (yesterday's print).
  - **Value area:** a long needs the hourly close above yesterday's value-area high, a short a close below its low. Yesterday is the previous UTC day, from a 24-row profile of 1-minute bars. If the desk can't get the bars, this rule is off and the alert says so.
- **Stop:** 1.5 × ATR, then a trailing stop 5 × ATR behind the best price.
- **24h check:** at the 24th hourly close, close the trade if it isn't at least +0.5R.
- **Maximum hold:** 72 hours.
- **Size:** 1% risk, split if another trade in the same direction is open.

**Current, option C at top 20% (since 11 Dec 2026), all 8 coins:** 1,671 trades (5.9 a week), profit factor 1.89 (2021–24 1.69, 2025–26 2.19), win rate 33%, average win +3.8R / loss −1.0R, +981R, worst drawdown −48R at full 1% on every trade (the account's worst drawdown with split sizing, both strategies, was −15.6%). At top 15%: 1,339 trades, PF 1.97, +853R. The table is BTC, ETH and SOL only.

| Strategy 2, Jul 2021–Nov 2026 | Old rules | Recommended rules | + value-area rule (10 Dec 2026) |
|---|---|---|---|
| Trades | 664 (2.3 a week) | 509 (1.8 a week) | 451 (1.6 a week) |
| Profit factor | 1.84 | 2.39 | 2.59 |
| Profit factor 2021–24 / 2025–26 | 1.66 / 2.14 | 2.16 / 2.71 | 2.25 / 3.12 |
| Win rate | 32% | 37% | 37% |
| Average win / average loss | +3.9R / −1.0R | +4.1R / −1.0R | +4.3R / −1.0R |
| Total | +376R | +442R | +443R |
| Worst drawdown | −36R | −15R | −15R |

- **By year (current rules):** profit factor 3.03 (2021), 1.33, 2.38, 2.47, 2.99 and 3.29 (2026). 2022 is the one year the value-area rule made worse (it was 1.52). **By coin:** BTC 1.96, ETH 3.53, SOL 2.49.
- **Robustness:** in a month-block bootstrap, the recommended rules beat the old in 98.9% of resamples. In a nested walk-forward (rules re-chosen each year from past trades only), their out-of-sample profit factor was 2.20–2.65, against 2.05 for the old rules. The value-area rule then raised the profit factor in 99% of resamples, but only in 87% for 2021–24 on its own, so the older data supports it less. It behaves much like "close in the top (or bottom) part of yesterday's range" (correlation 0.93), so part of what it measures is price position, not volume.
- **What the filters removed:** breakouts removed by the trend, volatility and Fear & Greed filters had a profit factor of about 1.25 in the backtest. Those removed by the value-area rule had about 1.8: still profitable, so the total stays about the same. The ones kept had 2.6. Every qualifying breakout, taken or skipped, is logged in `bo_setups_log.csv`.
- **Live code check:** on 300 historical breakouts, the desk's filter code matched the research values exactly. Its trade manager reproduced all 509 backtest trades of the recommended rules, with the same exit bar and R, including the 56 that the 24h check closed. The value-area code (`vp_lib.py`) gave exactly the research's value-area positions and the same take/skip decision on every setup.
- **If the breakout model is retrained**, the desk prints a warning and falls back to the model file's own thresholds until `BO_THR` in `desk.py` is recomputed. The new values are the 85th percentile of each coin's last six months of out-of-sample scores.

### The breakout model itself (walk-forward, never scored on data it trained on)
This version drops three inputs that need 84 days of positioning history, because Binance's live API only keeps 30 days. Profit factor of its top-7% signals with the old exits, before the new filters (about 3 a month per coin):

| Coin | 2022–24 | 2025–26 |
|---|---|---|
| BTC | 1.67 | 1.99 |
| ETH | 1.81 | 3.24 |
| SOL | 1.10 | 1.83 |

- The model file's own thresholds (top 7%) come from the last six months of scores: BTC 0.32, ETH 0.32, SOL 0.30. The desk now uses the top-20% thresholds above.
- **Feature check:** on 18 past events, the live code reproduced every model input exactly.
- **Replay check:** a replay on 4–7 Nov 2026 BTC data took a short at 79,659 on the Asia-low break and trailed the stop down to 76,594, a gain of +5.4R open.

## How good Strategy 1 is (walk-forward 2021–26, one trade per coin, 0.1% costs)
**Rules:**
- **Setup:** a W at the previous-day or previous-week low (an M at the high), entered on the 15m close through the neckline.
- **Model score:** must be in its top 20%.
- **Filters**, all three must pass:
  - **Depth:** skip if the pattern is 2.5 ATR deep or less.
  - **Crowding:** skip if top-trader accounts lean the same way as the trade by z 0.5 or more against their 30-day norm. If positioning data is missing, the trade passes.
  - **Fear & Greed:** no longs below 35, no shorts above 65 (yesterday's print).
  - **Value area:** skip a long whose entry is above the value-area high of the 7 full UTC days before the setup's day, and a short whose entry is below that value area's low. If the data is missing, the trade passes.
- **Stop:** fixed, just beyond the lows. There is no target.
- **12h check:** close the trade if it is still below the entry.
- **Exit:** after 72 hours if nothing else has closed it.
- **Size:** 0.25% risk.

Strategy 1 runs on BTC, ETH and SOL only, with the Fear & Greed gate on (option B had it off for part of 11 Dec: 648 trades, PF 1.54).

| Measure | Rules of 10 Dec 2026 (with the value-area rule) | Recommended rules without it | Previous rules (Fear & Greed 25/75, positioning as a paper flag) | Original (72h hold, no gate) |
|---|---|---|---|---|
| Trades | 350 (about 1.1 a week) | 426 (about 1.4 a week) | 990 (about 3.2 a week) | 875 |
| Profit factor | 2.20 | 1.95 | 1.27 | 1.13 |
| Profit factor 2021–24 / 2025–26 | 2.21 / 2.19 | 1.99 / 1.85 | about 1.3 / 1.2 | |
| Win rate | 35% | 34% | 27% | 32% |
| Average win / average loss | +3.2R / −0.8R | +2.9R / −0.8R | +2.8R / −0.8R | +2.4R / −1.0R |
| Average hold | about 37h | about 36h | about 32h | about 40h |
| Worst drawdown | −12R | −12R | −41R | −74R |
| Results by year | 2021 +61R, 2022 +36R, 2023 +40R, 2024 +9R, 2025 +43R, 2026 +27R | 2021 +59R, 2022 +34R, 2023 +40R, 2024 +11R, 2025 +34R, 2026 +26R | 2021 +7R, 2022 +35R, 2023 +38R, 2024 +49R, 2025 +32R, 2026 −3R | 2021 −24R, 2022 +7R, 2023 +37R, 2024 +59R, 2025 +2R, 2026 −1R |

- **What the filters removed:** setups removed by the crowding rule had a profit factor of 0.75 (−84R in total). Shallow patterns had 0.85 (−35R). Fear & Greed between 25 and 35 (for shorts, between 65 and 75) had 0.95 (−12R). Trades beyond the 7-day value area had 0.70 (−12R), and lost money in 5 of the 6 years.
- **Robustness:** in a month-block bootstrap the recommended rules beat the previous ones in about 100% of resamples. In a nested walk-forward (rules re-chosen each year from past trades only), their out-of-sample profit factor was 1.83–2.62, against 1.34 for the previous rules. The value-area rule then raised the profit factor in 100% of resamples (97% for 2021–24, 100% for 2025–26). It overlaps with "skip when price is in the top 20% of the 7-day range" (correlation 0.82), but did better than that rule (2.21 against 2.03). Most nearby versions (5–10 days, other cut-offs) also helped, but less (profit factor about 2.0–2.1). The 7-day window at the edge was the best of 36 tried, so expect part of the gain to be luck in picking it.
- **Why the exits stay the same:** of 34 exit rules tested, only an early "not working" check beat the 72h hold. Every profit target and tight trailing stop lost money, because it cut the few big winners. Value-area targets did worse too: the far edge of yesterday's value area as a target gave a profit factor of 1.62, the POC 1.72. Full report: `..\reports\Crypto sentiment signals and exits.md`.
- **Be careful with these numbers:** the filters were chosen after looking at the same 2021–26 data. Positioning data only starts in December 2021 for ETH and SOL. Expect less live. Paper-trade for at least 3 months, then risk real money only at 0.25% per trade.
- **Your own record:** every qualifying setup, whether taken or skipped (and why), is logged in `mr_setups_log.csv`. Binance positioning is logged every 15 minutes in `positioning_log.csv`, because Binance keeps only 30 days of it.
- **Without the ML filter, the same W/M setups lose money after costs.**
- **Live check:** the live code reproduced the history's setups and take/skip decisions on 95–100% of late-November 2026 setups.
- **Retraining:** `python train_mr.py` rebuilds the model from `btc_data\parquet` and rewrites `mr_model.json` with fresh backtest figures. It then runs `backtest_rules.py`, which re-computes the current-rules figures. You can also run `python backtest_rules.py` on its own; it doesn't change the model. Both need `pyarrow` to read the history (`python -m pip install pyarrow`).

## Files
- `desk.py`: the desk (data, all models, Strategy 2 rules and filters, alerts, dashboard server)
- `mr_lib.py`, `train_mr.py`, `backtest_rules.py`, `mr_model.txt/json`: Strategy 1 (pattern rules, depth / crowding / Fear & Greed / value-area filters, 12h check, training, current-rules backtest)
- `vp_lib.py`: value areas for the two value-area rules, the same code the backtests use
- `bo_lib.py`: breakout features, the same code used in testing
- `range_alerts.py`, `range_lib.py`: range model and range alerts
- `breakout_model.joblib`, `range_model_*.txt/json`: the trained models (data to 6 Dec 2026). Retrain quarterly.
- `dashboard.html`: the page you see in VS Code
- Output goes to `C:\Users\<you>\trading_desk`:
  - `alerts.log`: every alert.
  - Trades taken: `signals.csv` (Strategy 2) and `mr_signals.csv` (Strategy 1).
  - Every qualifying setup, taken or skipped, with the reason: `bo_setups_log.csv` and `mr_setups_log.csv`.
  - `positioning_log.csv`: Binance positioning, every 15 minutes.
  - Alert charts.
  - `desk_state.json`: open trades, so they survive a restart.

This is decision support, not an auto-trader. It never places orders.
