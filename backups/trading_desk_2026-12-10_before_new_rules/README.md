# Trading Desk for VS Code (BTC, ETH, SOL)

One script watches all three coins and runs a live dashboard you open inside VS Code.
- **Ranges:** the range model defines the active range and alerts you when it breaks.
- **Breakout strategy:** the ML breakout model tells you when to take a trade. It gives you the entry, the stop and an hourly trailing stop, and tells you when the trade is closed.

## Set up (once)
1. Install **Python 3.11–3.13** (python.org, and tick "Add to PATH") and **VS Code** with the **Python** extension.
2. Unzip this folder, then in VS Code use **File → Open Folder** to open it.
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

**Telegram (optional):** every alert (entry, stop, stop moves, the 12h check, exits, skipped setups) also goes to your phone.
1. In Telegram, message **@BotFather**, send `/newbot`, and follow the steps. It gives you a token like `123456789:AA...`.
2. Open your new bot and send it any message, such as "hi".
3. In a browser, open `https://api.telegram.org/bot<TOKEN>/getUpdates`, replacing `<TOKEN>` with your token. Find `"chat":{"id":` and copy the number after it. That's your chat ID.
4. In PowerShell, run `setx TELEGRAM_TOKEN "<token>"` and `setx TELEGRAM_CHAT_ID "<chat id>"`, then close the terminal and open a new one.
5. Test it with `python desk.py --test-telegram`. When it works, start the desk as usual; its first line says `Telegram alerts: ON`.

Keep the token out of files and screenshots; anyone who has it can send messages as your bot.

## The three things the desk shows
1. **Range** (range model): a range is established, with buy and sell zones.
2. **Strategy 1 · Mean reversion** (W/M at the previous-day or previous-week level): experimental, paper-trade first.
3. **Strategy 2 · Breakout** (breakout model): the tested strategy.

## What the alerts mean
| Alert | What to do |
|---|---|
| **STRATEGY 1 · TAKE MEAN-REVERSION LONG/SHORT** | A W at the previous-day or previous-week low (an M at the high for a short) just closed through its neckline, the model scored it in its top 20%, and the Fear & Greed gate allows that side. Enter at market. The stop shown is just beyond the two lows; it is fixed, so never move it. There is no target. **12h check:** at the time shown, if price is still on the losing side of the entry, close at market (the desk alerts you). Otherwise close at market at the 72-hour time if the stop isn't hit. Use 0.25% risk, and paper-trade it first. |
| PAPER FLAG line in a Strategy 1 alert | Top-trader accounts are leaning the same way as the trade compared with their last 30 days. In the backtest such trades did worse. For now it is information only: take the trade as normal. It is being paper-tested until about March–June 2027 before it is allowed to block trades. |
| **STRATEGY 1 · SKIPPED LONG/SHORT** | A setup qualified, but the Fear & Greed gate blocked it: no longs while yesterday's index is below 25 (extreme fear), no shorts while it is above 75 (extreme greed). Don't take it. |
| **STRATEGY 1 · MEAN-REVERSION TRADE CLOSED** | The stop was hit, the 12h check failed, or 72 hours passed. The alert gives the result in R. |
| **STRATEGY 2 · TAKE BREAKOUT LONG/SHORT** | Enter at market. Place the stop shown, which is 1.5 × ATR away. There is no fixed target. |
| **STRATEGY 2 · MOVE STOP** (alert, at most once an hour) | Move your exchange stop to the new level. It trails 5 × ATR behind the best price. There is no take-profit: the trailing stop is the exit. |
| **STRATEGY 2 · BREAKOUT TRADE CLOSED** | The stop was hit or 72 hours passed. The alert gives the result in R. |
| **RANGE DEFINED** | You can fade the buy or sell zones, but only with order-flow confirmation. Stops go 25% of the width outside the range. |
| **BREAKOUT of the range** | Treat it as a possible false break. If price closes back inside, it failed. |
| Caution: breaks a strong range | A breakout signal fired out of a range the model rated strong. These mostly failed in testing. Skip or take half size. |

**Sizing:** use 1% risk per trade. If another trade in the same direction is already open on a different coin, the alert tells you to split the risk, matching the backtest.

## How good the breakout model is (walk-forward, never scored on data it trained on)
This version drops three inputs that need 84 days of positioning history, because Binance's live API only keeps 30 days. Profit factor of the trades it takes (about 3 a month per coin):

| Coin | 2022–24 | 2025–26 |
|---|---|---|
| BTC | 1.67 | 1.99 |
| ETH | 1.81 | 3.24 |
| SOL | 1.10 | 1.83 |

- The thresholds come from the last six months of scores: BTC 0.32, ETH 0.32, SOL 0.30.
- **Feature check:** on 18 past events, the live code reproduced every model input exactly.
- **Replay check:** a replay on 4–7 Nov 2026 BTC data took a short at 79,659 on the Asia-low break and trailed the stop down to 76,594, a gain of +5.4R open.

## How good Strategy 1 is (walk-forward 2021–26, one trade per coin, 0.1% costs)
| Measure | Current rules (12h check + Fear & Greed gate) | Before (72h hold, no gate) |
|---|---|---|
| Profit factor | 1.27 | 1.13 |
| Win rate | 27% | 32% |
| Average win / average loss | +2.8R / −0.8R | +2.4R / −1.0R |
| Average hold | about 32h | about 40h |
| Worst drawdown | −41R | −74R |
| Trades | about 165 a year across the three coins | about 146 a year |
| Results by year | 2021 +7R, 2022 +35R, 2023 +38R, 2024 +49R, 2025 +32R, 2026 −3R | 2021 −24R, 2022 +7R, 2023 +37R, 2024 +59R, 2025 +2R, 2026 −1R |

- **Why these rules (10 Dec 2026 research):** of 34 exit rules tested, only an early "not working" check beat the 72h hold. Every profit target and tight trailing stop lost money, because it cut the few big winners. Fear & Greed behaved as a trend label: W longs bought in extreme fear lost 82R in total. A funding-rate filter was also tested and did not help. Full report: `..\reports\Crypto sentiment signals and exits.md`.
- **Be careful with these numbers:** the rules were chosen after looking at the same 2021–26 data, and extreme fear/greed has had only about 10–20 separate episodes since 2018. Expect less live. Paper-trade for at least 3 months, then risk real money only at 0.25% per trade.
- **Positioning flag (paper only, from 10 Dec 2026):** the alert and dashboard flag trades where top-trader accounts lean the same way as the trade compared with their 30-day norm. In the backtest it raised profit factor to about 1.4 with both filters but halved the trades, and no outside study supports it. After 3–6 months, compare flagged and unflagged trades in `mr_setups_log.csv` before letting it block trades.
- **Your own record:** every qualifying setup (taken, skipped by the gate, or flagged) is logged in `mr_setups_log.csv`, and Binance positioning is logged every 15 minutes in `positioning_log.csv`, because Binance keeps only 30 days of it.
- **Without the ML filter, the same W/M setups lose money after costs.**
- **Live check:** the live code reproduced the history's setups and take/skip decisions on 95–100% of late-November 2026 setups.
- **Retraining:** `py train_mr.py` rebuilds the model from `btc_data\parquet` and rewrites `mr_model.json` with fresh backtest figures. It then runs `backtest_rules.py`, which re-computes the current-rules figures. You can also run `py backtest_rules.py` on its own; it doesn't change the model.

## Files
- `desk.py`: the desk (data, all models, alerts, dashboard server)
- `mr_lib.py`, `train_mr.py`, `backtest_rules.py`, `mr_model.txt/json`: Strategy 1 (pattern rules, 12h check, Fear & Greed gate, positioning flag, training, current-rules backtest)
- `bo_lib.py`: breakout features, the same code used in testing
- `range_alerts.py`, `range_lib.py`: range model and range alerts
- `breakout_model.joblib`, `range_model_*.txt/json`: the trained models (data to 6 Dec 2026). Retrain quarterly.
- `dashboard.html`: the page you see in VS Code
- Output goes to `C:\Users\<you>\trading_desk`: `alerts.log`, `signals.csv`, alert charts, and `desk_state.json` (open trades survive a restart)

This is decision support, not an auto-trader. It never places orders.
