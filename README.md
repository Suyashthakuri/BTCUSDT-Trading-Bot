# BTCUSDT Trading Bot: a trading desk for BTC, ETH and SOL

A trading desk that runs on your own Windows PC and watches the Binance USDT-margined perpetual futures **BTCUSDT, ETHUSDT and SOLUSDT** around the clock. When one of its two machine-learning strategies finds a trade, it tells you what to do in plain words: the side, the entry, the stop, where to move the trailing stop, and when to get out. Alerts appear on a live dashboard inside VS Code and, if you set it up, on your phone through Telegram.

> [!IMPORTANT]
> **It never places orders.** Despite the repository's name, this is not an auto-trader. It needs no exchange account and no API keys: it only reads public market data. You place, move and close every trade yourself.

> [!WARNING]
> **Not financial advice.** All results below are backtests, and the rules were tuned on the same 2021–26 history they were tested on, so expect less in live trading. Paper-trade first, and only risk money you can afford to lose: leveraged futures can lose money quickly.

![The trading desk dashboard](trading_desk/preview_dashboard.png)

*The dashboard on 10 Dec 2026 at 20:15 Sydney time, with the visible-range volume profile on the right of the chart. After a 35% fall in a month, the filters were blocking almost every trade, so nothing was open.*

## Contents

1. [What it does](#what-it-does)
2. [What's in this repository](#whats-in-this-repository)
3. [What you need](#what-you-need)
4. [Setup, step by step](#setup-step-by-step)
5. [Running the desk](#running-the-desk)
6. [Telegram alerts (optional)](#telegram-alerts-optional)
7. [What to do when an alert arrives](#what-to-do-when-an-alert-arrives)
8. [Position size](#position-size)
9. [The trading rules](#the-trading-rules)
10. [Backtest results](#backtest-results)
11. [History data and retraining](#history-data-and-retraining)
12. [Updating your copy on GitHub](#updating-your-copy-on-github)
13. [Security](#security)
14. [Troubleshooting](#troubleshooting)

## What it does

The desk checks the market every 15 minutes and runs its models at every hourly close. It shows three things:

| | What it watches for | How to use it |
|---|---|---|
| **1 · Ranges** | The range model marks the current trading range (0.6–5% wide, with at least an 80% chance of holding), with buy and sell zones. It alerts when a 15-minute candle closes outside the range. | Background for your own trading |
| **2 · Strategy 1: mean reversion** | A W (double bottom) at the previous day's or previous week's low, or an M (double top) at the high. Its neckline must break, its score must be in the top 20% of its own ML model, and it must pass four filters. | Experimental: paper-trade first, then 0.25% risk |
| **3 · Strategy 2: breakout** | A 1-hour close beyond the 24-hour, 3-day, 7-day, previous-day, previous-week or Asia-session high or low. Its score must be in the coin's top 20% of the breakout model, and it must pass two filters. | The main strategy: 1% risk |

For each trade it gives you the entry, the stop, the checks and the exit time. It then follows the trade until it's closed and reports the result in R, the multiple of what you risked: +2R means you made twice your risk.

The dashboard chart also shows:
- **Order flow:** taker delta and CVD. It's for your own reading; no model or rule uses it.
- **A volume profile,** like TradingView's: either for the visible range (VPVR) or one per day. It marks the POC, the value area and naked POCs. Two filters use value areas: Strategy 1 uses the 7-day value area and Strategy 2 uses yesterday's (see [The trading rules](#the-trading-rules)).

Both strategies use the "recommended" rule set and the two value-area filters (10 Dec 2026), with every filter on, and since 11 Dec 2026 **option C**: Strategy 2 also runs on BNB, XRP, DOGE, LINK and AVAX (Strategy 1 stays on BTC, ETH and SOL) and takes each coin's top 20% of model scores (top 15% before). In the Jul 2021–Nov 2026 backtest that gave about **7.0 trades a week** together, a **profit factor of 1.93** (gross profit ÷ gross loss) and an average month of +7.8% (worst month −15.2%). With three coins it was 2.7 a week, 2.45 and +5.9%. (Option B, which switched the Fear & Greed and volatility filters off, ran for part of 11 Dec and was reverted.) See [Backtest results](#backtest-results).

## What's in this repository

```text
BTCUSDT-Trading-Bot/
├── README.md                       this page
├── trading_desk/                   the desk: open THIS folder in VS Code
│   ├── desk.py                     start here: runs everything and serves the dashboard
│   ├── dashboard.html              the dashboard page
│   ├── mr_lib.py                   Strategy 1: W/M pattern rules and filters
│   ├── vp_lib.py                   value areas for the two value-area filters (same code as in testing)
│   ├── bo_lib.py                   Strategy 2: breakout features (same code as in testing)
│   ├── range_alerts.py             range model and range alerts
│   ├── range_lib.py                range model features (same code as in training)
│   ├── breakout_model.joblib       Strategy 2 model (trained on data to 6 Dec 2026)
│   ├── mr_model.txt / .json        Strategy 1 model, its threshold and test results
│   ├── range_model_*.txt / .json   range models, one per coin
│   ├── train_mr.py                 retrains the Strategy 1 model (needs the history data)
│   ├── backtest_rules.py           re-runs the Strategy 1 backtest (needs the history data)
│   ├── mr_training_setups.parquet  the Strategy 1 setups that backtest_rules.py uses
│   ├── requirements.txt            the Python packages
│   ├── .vscode/tasks.json          two VS Code tasks: install the packages, start the desk
│   ├── preview_dashboard.png       the screenshot above
│   └── README.md                   every alert, rule and test result in detail
├── reports/                        research reports and equity curves
├── research_notes/                 the notes behind those reports
└── backups/                        the desk files from before the 10 Dec 2026 rule change
```

## What you need

- **A Windows 10 or 11 PC that stays on and awake** while you want alerts. These steps are for Windows. The code is plain Python and should also run on macOS or Linux, but that hasn't been tested.
- **Python 3.11 to 3.14, 64-bit.** The desk is run on Python 3.14.
- **VS Code** with the **Python** extension. This is optional: you can also start the desk from any terminal and open the dashboard in any browser.
- **Internet access** to Binance's public market data (`api.binance.com` and `fapi.binance.com`) and to `api.alternative.me` for the Crypto Fear & Greed Index. No accounts or keys are needed. Binance's API isn't available in some countries (the United States, for example); there the desk can't get prices.
- **Git** (optional): only to download with `git clone` or to push your own changes.

## Setup, step by step

### 1. Download the code

**Without Git:** on this repository's page, click the green **Code** button, then **Download ZIP**. Right-click the ZIP file, choose **Extract All…**, and extract it somewhere easy to find, such as your Documents folder.

**With Git:**

```powershell
git clone https://github.com/Suyashthakuri/BTCUSDT-Trading-Bot.git
```

Everything the desk needs to run is included, the trained models too.

### 2. Install Python

1. Go to [python.org/downloads](https://www.python.org/downloads/) and download Python 3.14 for Windows.
2. Run the installer and accept the defaults. If you see an option to add Python to PATH (for example a box called **Add python.exe to PATH**), turn it on.
3. Open a **new** PowerShell window (Start menu, type `PowerShell`) and run:

   ```powershell
   python --version
   ```

   It should print `Python 3.14.x` (anything from 3.11 to 3.14 is fine). If the command isn't recognised, or the Microsoft Store opens, see [Troubleshooting](#troubleshooting).

### 3. Install VS Code and open the desk

1. Install VS Code from [code.visualstudio.com](https://code.visualstudio.com/).
2. In VS Code, open **Extensions** (Ctrl+Shift+X), search for **Python** (published by Microsoft) and click **Install**.
3. Choose **File → Open Folder…** and select the **`trading_desk`** folder inside the download, not the top folder. The two ready-made tasks live in `trading_desk\.vscode\tasks.json`, so VS Code only shows them when `trading_desk` is the folder you opened.
4. If VS Code asks **Do you trust the authors of the files in this folder?**, choose **Yes, I trust the authors**. Tasks don't run in Restricted Mode.

### 4. Install the Python packages

1. Choose **Terminal → Run Task… → Install trading desk packages**.
   You can also open a terminal (**Terminal → New Terminal**) and run:

   ```powershell
   python -m pip install -r requirements.txt
   ```

2. Wait for it to finish; it can take a few minutes. The last line should start with `Successfully installed` (or say that every requirement is already satisfied).
3. **Keep scikit-learn at exactly version 1.9.1.** `requirements.txt` already pins it. The breakout model was saved with that version, and another version may refuse to load it or score differently.

## Running the desk

### Start it

1. Choose **Terminal → Run Task… → Start trading desk**, or run `python desk.py` in a terminal in the `trading_desk` folder.
2. After a few seconds the terminal shows something like this:

   ```text
   Telegram alerts: OFF (set TELEGRAM_TOKEN and TELEGRAM_CHAT_ID to turn on)
   Loading models...
   Strategy 2 thresholds (top 20% of scores): BTC 0.283, ETH 0.287, SOL 0.276, BNB 0.286, XRP 0.283, DOG 0.288, LIN 0.278, AVA 0.280
   Dashboard: http://localhost:8765   (VS Code: Ctrl+Shift+P -> Simple Browser: Show)
   ```

3. Open the dashboard: press **Ctrl+Shift+P**, type **Simple Browser: Show**, press Enter, and enter `http://localhost:8765`. You can drag that tab beside your code, or open the same address in Chrome or Edge. Click **BTC**, **ETH** or **SOL** at the top right to switch coins. Above the chart, **VPVR**, **Daily VP** and **VP off** switch the volume profile, and the rows menu sets its detail. See [Volume profile](trading_desk/README.md#volume-profile-on-the-chart) for how to read it.
4. **Leave the terminal running.** The desk checks every 15 minutes and runs the models at each hourly close. The dashboard refreshes by itself.
5. **Keep the PC awake.** The desk can't alert you while the PC sleeps. In the Windows power settings, set sleep to **Never** while plugged in.

### Stop and restart

- To stop the desk, click in its terminal and press **Ctrl+C**, or close the terminal with the trash-can icon (**Kill Terminal**).
- **Closing VS Code also stops the desk.** Start it again with the same task. Open trades are saved in `desk_state.json`, so they survive a restart, but new signals that came up while it was off are missed.
- **Run only one desk at a time.** A second copy would send every alert twice.

### Options

| Command | What it does |
|---|---|
| `python desk.py` | Watches all eight coins (Strategy 2 on all; ranges and Strategy 1 on BTC, ETH, SOL) |
| `python desk.py --coins BTCUSDT ETHUSDT` | Watches only the coins you list |
| `python desk.py --zone-alerts` | Also alerts when price enters a range's buy or sell zone |
| `python desk.py --port 8800` | Serves the dashboard on another port (then open `http://localhost:8800`) |
| `python desk.py --out D:\desk_output` | Writes the desk's files to another folder |
| `python desk.py --test-telegram` | Sends one Telegram test message and stops |

You can combine options. To use them, type the command in a terminal instead of running the task.

### Where the desk writes its files

Everything goes to **`C:\Users\<you>\trading_desk`**, a folder in your user profile, not in the repository, so your own logs never end up on GitHub.

| File | What's in it |
|---|---|
| `alerts.log` | Every alert |
| `signals.csv`, `mr_signals.csv` | Trades taken by Strategy 2 and by Strategy 1 |
| `bo_setups_log.csv`, `mr_setups_log.csv` | Every qualifying setup, taken or skipped, with the reason |
| `positioning_log.csv` | Binance top-trader positioning every 15 minutes (Binance itself keeps only 30 days) |
| `range_history.csv` | The ranges the range model defined |
| `desk_state.json` | Open trades, so they survive a restart |
| `*.png` | The chart sent with each alert |
| `index.html`, `data.json` | The dashboard page and its data |

Some of these files only appear after the first alert or trade.

## Telegram alerts (optional)

Every alert can also go to your phone: entries (with a chart), stop moves, the 12h and 24h checks, exits and skipped setups.

1. In Telegram, message **@BotFather**, send `/newbot` and follow the steps. It gives you a token like `123456789:AA...`. Keep it secret: anyone who has it can send messages as your bot.
2. Open your new bot and send it any message, such as "hi". A bot can't message you until you've messaged it first.
3. In a browser, open `https://api.telegram.org/bot<TOKEN>/getUpdates`, replacing `<TOKEN>` with your token (keep the word `bot` in front of it). Find `"chat":{"id":` and copy the number after it: that's your chat ID. If the page shows `"result":[]`, send the bot another message and reload.
4. In PowerShell, run these two commands with your own values:

   ```powershell
   setx TELEGRAM_TOKEN "123456789:AA..."
   setx TELEGRAM_CHAT_ID "123456789"
   ```

   Each should reply `SUCCESS: Specified value was saved.`
5. **Close VS Code completely and reopen it.** A new terminal tab isn't enough: VS Code only picks up new environment variables when it restarts.
6. Test it by running `python desk.py --test-telegram` in the `trading_desk` folder. Your phone should get "Trading desk test: Telegram alerts are working." Then start the desk as usual; its first line now says `Telegram alerts: ON`.

The token is never stored in this repository: the desk reads it from those two environment variables. If it ever leaks, send `/revoke` to @BotFather to get a new one, then repeat step 4.

## What to do when an alert arrives

Each alert spells out what to do. All times in alerts are Sydney time, and the alerts say so. In short:

| Alert | What to do |
|---|---|
| **STRATEGY 2 · TAKE BREAKOUT LONG/SHORT** | Enter at market and place the stop shown, 1.5 × ATR away. There's no take-profit. The alert also gives a **24h check** time and price: if the trade isn't at least +0.5R by then, close it at market (the desk reminds you). Otherwise the trailing stop or the 72-hour limit closes it. |
| **STRATEGY 2 · MOVE STOP** | Move your stop on the exchange to the new level. It trails 5 × ATR behind the best price, moves only in your favour, and changes at most once an hour. |
| **STRATEGY 2 · BREAKOUT TRADE CLOSED** | The stop was hit, the 24h check failed, or 72 hours passed. If it was the check or the time limit, close at market now; if the stop was hit, your exchange stop has already closed it. The alert gives the result in R. |
| **STRATEGY 1 · TAKE MEAN-REVERSION LONG/SHORT** | Enter at market and place the fixed stop shown, just beyond the two lows (or highs). Never move it. There's no target. **12h check:** if price is still on the losing side of the entry at the time shown, close at market (the desk reminds you). Otherwise, if the stop isn't hit, close at market at the 72-hour time shown. Use 0.25% risk, and only after paper-trading it. |
| **STRATEGY 1 · MEAN-REVERSION TRADE CLOSED** | The stop was hit, the 12h check failed, or 72 hours passed. As above: close at market unless the stop already did. |
| **SKIPPED** (either strategy) | A setup scored well, but a filter blocked it. Nothing to do. It's logged so you can review the filters later. |
| **RANGE DEFINED** | Background information. You may fade the buy or sell zone, but only with order-flow confirmation, with the stop 25% of the range's width outside it. |
| **BREAKOUT UP/DOWN of the range** | Treat it as a possible false break: if price closes back inside the range, the break failed. |
| A **Caution** line about a strong range | A breakout fired out of a range the model rated strong. These mostly failed in testing: skip it or take half size. |

The full table, with every detail, is in [trading_desk/README.md](trading_desk/README.md#what-the-alerts-mean).

## Position size

The alerts give the **risk** for each trade (1% of your account for Strategy 2, 0.25% for Strategy 1), not the position size. Work the size out from the distance to the stop:

```text
position size (in coins) = (account × risk %) ÷ (distance from entry to stop)
```

**Example:** a 10,000 USDT account, and a Strategy 2 short on BTC at 48,000 with the stop at 48,900.

- Risk: 1% of 10,000 = 100 USDT.
- Distance to the stop: 48,900 − 48,000 = 900.
- Size: 100 ÷ 900 = **0.111 BTC**, a position of about 5,330 USDT. If the stop is hit, you lose about 100 USDT plus fees.

Two more points:

- If a Strategy 2 alert says **split size**, another trade in the same direction is already open on a different coin. Use the smaller risk the alert gives (for example 50% of normal).
- Leverage only changes how much margin the position ties up, not what you lose at the stop. Keep the liquidation price well beyond the stop.

## The trading rules

Since 10 Dec 2026 both strategies use the "recommended" rule set, plus two value-area filters added the same day. Since 11 Dec 2026 ("option C") Strategy 2 also runs on BNB, XRP, DOGE, LINK and AVAX; every filter below blocks. The ML models didn't change; the rules decide which of their signals to take and when to get out.

**Strategy 2 · Breakout** (the main strategy)

- **Entry:** a 1-hour close beyond the 24-hour, 3-day, 7-day, previous-day, previous-week or Asia-session high or low.
- **Model score:** in the coin's top 20% (thresholds: BTC 0.283, ETH 0.287, SOL 0.276, BNB 0.286, XRP 0.283, DOGE 0.288, LINK 0.278, AVAX 0.280; top 15% until 11 Dec 2026).
- **Filters** (both must pass):
  - **Trend:** skip if the coin has moved 10% or more against the trade over the last 30 days.
  - **Volatility:** skip if hourly ATR, as a % of price, is 1.2 × or more its median over the previous 90 days.
  - **Fear & Greed:** no longs below 35, no shorts above 65 (yesterday's print).
  - **Value area:** a long needs the hourly close above yesterday's value-area high, a short a close below its low. "Yesterday" is the previous UTC day, from a 24-row volume profile of 1-minute bars. If the desk can't get the bars, this filter is off and the alert says so.
- **Stop:** 1.5 × ATR, then a trailing stop 5 × ATR behind the best price, updated hourly.
- **24h check:** at the 24th hourly close, close the trade unless it's at least +0.5R.
- **Maximum hold:** 72 hours.
- **Risk:** 1% a trade, split when another trade in the same direction is open.

**Strategy 1 · Mean reversion** (experimental)

- **Setup:** a W at the previous-day or previous-week low (an M at the high), entered on the 15-minute close through the neckline.
- **Model score:** in its own model's top 20%.
- **Filters** (all three must pass):
  - **Depth:** the pattern must be more than 2.5 ATR deep.
  - **Crowding:** skip if Binance's top-trader accounts already lean the same way as the trade, at z 0.5 or more against their 30-day norm. If that data is missing, the trade passes.
  - **Fear & Greed:** no longs below 35, no shorts above 65 (yesterday's print).
  - **Value area:** skip a long whose entry is above the value-area high of the 7 full UTC days before the setup's day, and a short whose entry is below that value area's low. If that data is missing, the trade passes.
- **Stop:** fixed, just beyond the two lows (or highs). No target.
- **12h check:** close the trade if price is still on the losing side of the entry.
- **Exit:** after 72 hours, if nothing else has closed it.
- **Risk:** 0.25% a trade.

> [!NOTE]
> On 10 Dec 2026, after a 30–35% fall in a month, almost everything was blocked: Fear & Greed was 5 (all longs), volatility was 1.6–2.5 × normal (all breakouts). Option C adds trades by adding coins, not by loosening filters, so in a market like that it is still mostly blocked.

## Backtest results

**Current: option C at top 20%** (since 11 Dec 2026), Jul 2021–Nov 2026 backtest (Strategy 1 at 0.25% risk, Strategy 2 at 1%, split between open same-direction trades):

| | 3 coins, top 15% (10 Dec 2026) | 8 coins, top 15% (11 Dec) | **8 coins, top 20% (current)** |
|---|---|---|---|
| Trades a week | 2.7 (S1 1.1, S2 1.6) | 5.8 (S1 1.1, S2 4.7) | **7.0 (S1 1.1, S2 5.9)** |
| Profit factor, combined / S1 / S2 | 2.45 / 2.21 / 2.59 | 2.01 / 2.21 / 1.97 | **1.93 / 2.21 / 1.89** |
| Average month (2021–24 / 2025–26) | +5.9% (+5.1% / +7.5%) | +7.2% (+6.4% / +8.6%) | **+7.8% (+6.5% / +10.2%)** |
| Median month | +3.6% | +5.7% | **+5.6%** |
| Worst month / worst drawdown | −6.9% / −9.6% | −14.2% / −14.2% | **−15.2% / −15.6%** |
| Months in profit | 74% | 74% | **68%** |
| 2026 to 6 Dec | 113 trades, +83.5% | 275 trades, +111.5% | **321 trades, +164.2%** |

Option B (Fear & Greed and volatility filters off, 3 coins; reverted): 5.05 a week, profit factor 1.85, +6.7% a month, worst month −13.5%.

Strategy 2 profit factor by coin at top 20% (all filters on): ETH 3.09, SOL 2.46, BTC 1.93, DOGE 1.68, XRP 1.65, LINK 1.64, BNB 1.59, AVAX 1.56 (at top 15%: ETH 3.53, SOL 2.49, BTC 1.96, DOGE 1.91, LINK 1.88, AVAX 1.83, BNB 1.50, XRP 1.41). The breakout model was trained on BTC/ETH/SOL only, so the new coins were scored out of sample; their thresholds use the same rule (top 20%: BNB 0.286, XRP 0.283, DOGE 0.288, LINK 0.278, AVAX 0.280). Strategy 1 is not run on the new coins (profit factor 1.0–1.45 there). XRP was weak in 2021–24 (PF 0.90) and BNB in 2021–24 (1.25). Worst month is about twice as deep as with three coins, and fewer months are in profit (68%); the extra trades from top 20% are weaker than the top-15% ones. The filters were tuned on the same data, so expect less live. The tables below are the 3-coin history.

**Both strategies together, 3 coins (10 Dec 2026)**, same backtest:

| | Old rules | Recommended rules | Recommended + value-area filters (10 Dec 2026) |
|---|---|---|---|
| Trades a week | 5.5 | 3.1 | 2.7 |
| Profit factor | 1.56 | 2.22 | 2.44 |
| Average month | +5.0% | +5.8% | +5.9% |
| Median month | +3.4% | +3.3% | +3.5% |
| Worst month | −14.6% | −8.3% | −6.9% |
| Worst drawdown | −23.6% | −12.9% | −10.5% |

The value-area filters raise the profit factor and shrink the losing months, but they don't add profit: they remove trades that did worse.

**Each strategy with the rules of 10 Dec 2026** (without the value-area filters in brackets; option C adds S2 on 5 coins: 1,339 S2 trades in all, PF 1.97):

| | Strategy 1 · Mean reversion | Strategy 2 · Breakout |
|---|---|---|
| Trades | 350, about 1.1 a week (426) | 451, about 1.6 a week (509) |
| Profit factor | 2.20 (1.95) | 2.59 (2.39) |
| Profit factor 2021–24 / 2025–26 | 2.21 / 2.19 (1.99 / 1.85) | 2.25 / 3.12 (2.16 / 2.71) |
| Win rate | 35% (34%) | 37% (37%) |
| Average win / average loss | +3.2R / −0.8R (+2.9R / −0.8R) | +4.3R / −1.0R (+4.1R / −1.0R) |
| Worst drawdown | −12R (−12R) | −15R (−15R) |

**2026 so far** (to 6 Dec, current rules): 113 trades, about 2.3 a week. Profit factor 2.92, +137.5R, or +83.5% of the account before compounding.

Read these numbers with care:

- The filters and thresholds were chosen after looking at the same 2021–26 history, so live results will probably be worse. The 7-day window for the Strategy 1 value-area filter was the best of 36 versions tried.
- A cluster of big winners in August 2026 lifts every version.
- Funding payments aren't included.
- Positioning data for ETH and SOL only starts in December 2021.

Results by year and by coin, the robustness checks and what the filters removed are in [trading_desk/README.md](trading_desk/README.md). The research behind the rules is in [reports/](reports/) and [research_notes/](research_notes/).

## History data and retraining

- **The live desk needs no history files.** It downloads what it needs from Binance and alternative.me as it runs.
- **The 1-minute history isn't in this repository.** It's several gigabytes, and GitHub doesn't accept files over 100 MB. You only need it to retrain Strategy 1 or to re-run its backtest. Those scripts look for it in `C:\Users\<you>\btc_data\parquet`:

  | File (BTC; for ETH and SOL, add the prefix `ETHUSDT_` or `SOLUSDT_`) | Columns used |
  |---|---|
  | `futures_klines_1m.parquet` | `date`, `open`, `high`, `low`, `close`, `volume`, `taker_buy_volume` |
  | `funding_rate.parquet` | `date`, `last_funding_rate` |
  | `metrics.parquet` | `date`, `sum_open_interest_value`, `count_toptrader_long_short_ratio` |

  `date` is a UTC timestamp. The other column names match Binance's public data files at [data.binance.vision](https://data.binance.vision/).
- **Reading these files needs one more package:** `python -m pip install pyarrow`.
- **To retrain Strategy 1,** run `python train_mr.py`. It rebuilds `mr_model.txt` and `mr_model.json` from the history, then runs `backtest_rules.py` to refresh the test results the dashboard shows. Restart the desk afterwards.
- **To re-run only the Strategy 1 backtest,** run `python backtest_rules.py`. It doesn't change the model.
- **Breakout and range models:** their training scripts aren't in this repository, and the model files were trained on data up to 6 Dec 2026. The desk only reads `breakout_model.joblib`, so don't edit or re-save it. If it's ever replaced by a retrained model, the desk prints a `WARNING` and uses the file's own, stricter thresholds (top 7%) until `BO_THR` in `desk.py` is recomputed for the new model.

## Updating your copy on GitHub

This part is for the repository's owner. After you change files on your PC, run this in a terminal in any folder inside the repository:

```powershell
git add -A
git commit -m "Describe what you changed"
git push
```

- The first push opens a browser window to sign in to GitHub. After that, Git remembers you.
- If PowerShell says `git` isn't recognised just after you installed Git, close VS Code completely and reopen it.
- On another PC, run `git clone https://github.com/Suyashthakuri/BTCUSDT-Trading-Bot.git` once, then `git pull` whenever you want the latest version.
- Your Telegram token and the desk's logs stay out of the repository: the token lives in environment variables, and the logs are in `C:\Users\<you>\trading_desk`.

## Security

- The desk never logs in to anything and needs no exchange API keys. Don't add any.
- Never put your Telegram token in a file in this repository. It belongs only in the `TELEGRAM_TOKEN` environment variable, and `.gitignore` already excludes `.env` files. If it leaks, `/revoke` it with @BotFather.
- The dashboard is served only to your own PC (`127.0.0.1`), so other devices on your network can't open it. Use Telegram to get alerts on your phone.

## Troubleshooting

| Problem | What to do |
|---|---|
| `python` isn't recognised, or typing it opens the Microsoft Store | Python isn't on your PATH. Run the Python installer again and turn on the option to add Python to PATH, then close and reopen VS Code (or PowerShell). |
| **Run Task** doesn't list the two desk tasks | You opened the top folder. Use **File → Open Folder…** and select `trading_desk`. If VS Code shows Restricted Mode, trust the folder. |
| The package install fails | Use 64-bit Python 3.11–3.14. Very new Python versions often don't have ready-made packages yet. |
| `Telegram alerts: OFF` | The desk can't see the two variables. Close VS Code completely, reopen it, and run `python desk.py --test-telegram`. |
| `Telegram test FAILED: 401` | The token is wrong or was revoked. |
| `Telegram test FAILED: 400` with "chat not found" | The chat ID is wrong, or you haven't sent your bot a message yet. |
| The dashboard won't load | The desk isn't running: start it again. If you used `--port`, open the address the terminal printed. |
| An error about port 8765 or `WinError 10048` | Another desk is already running. Keep that one and close this terminal. |
| `BTCUSDT: error …` lines | Usually a short network problem; the desk tries again at the next 15-minute check. If it keeps happening with HTTP 451 or 403, Binance's API is blocked where you are. |
| The Volume profile card says "data unavailable" | The dashboard needs the latest `desk.py`: stop the desk and start it again. If it keeps happening, the PC can't reach Binance right now. |
| `Strategy 1 model not loaded` | `mr_model.txt` or `mr_model.json` is missing or damaged. Download them again from this repository. |
| `WARNING: breakout_model.joblib was trained to …` | The breakout model file was replaced. See [History data and retraining](#history-data-and-retraining). |
| No alerts for days | Often normal: in rough markets the filters block almost everything. The dashboard's **Filters now** table shows what's blocked, and every skipped setup is logged. Also check that the PC didn't go to sleep. |
