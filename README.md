# Pocket AI Signals Bot

Telegram signal-only bot for Pocket Option OTC candles. It does not place trades.

## Strategy

- Timeframes: M1 and M3.
- EMA 9/21/50 trend alignment.
- RSI(14) momentum filter.
- MACD direction.
- Three-candle confirmation.
- Support/resistance breakout check.
- ATR volatility filter.
- Minimum technical score: 80/100. This score is **not** a probability of winning.
- Only fully closed candles are analysed. If the data provider cannot supply valid candles, the bot returns no signal.

## Telegram commands

- `/start` — subscribe this chat to automatic signals.
- `/scan` — run a manual scan.
- `/status` — show market-data status.
- `/result WIN` or `/result LOSS` — rate the latest unreviewed signal.
- `/stats` — show your recorded outcomes.
- `/help` — command list.

After at least 20 rated outcomes for an asset/timeframe, the scanner suppresses that pair if its historical win rate is below 50%. This is a conservative feedback filter, not a guarantee of improved returns.

## Environment variables

- `TELEGRAM_BOT_TOKEN` — Telegram bot token.
- `OTCHARTS_API_KEY` — OTCharts data key.
- `OTC_SYMBOL` — optional OTC symbol; defaults to `EURUSD_otc`.
- `SIGNAL_DB_PATH` — optional path for the SQLite feedback database; defaults to `signals.db`.

Keep API keys and bot tokens in deployment secrets. Never commit them.

## Important data limits

The current connector requests one OTC symbol on M1 and M3 to limit API usage. It does not scan every available asset. OTCharts' published free tier is limited to one selected book, five instruments and 200 requests in the first month; live streaming is not included. A provider-side pause or refusal cannot be fixed by changing the indicator code. Do not enable paid API access unless you choose to.

For reference: [OTCharts API limits and documentation](https://otcharts.com/api).

## Running

```bash
pip install -r requirements.txt
python main.py
```

The SQLite feedback database must live on persistent storage in production. On Render, set `SIGNAL_DB_PATH` to a path on an attached persistent disk (for example, `/var/data/signals.db`). Without persistent storage, recorded feedback can be lost when the host restarts or redeploys.

GitHub Actions is used for tests. Its hosted runner is not a permanent bot host; a continuously available Telegram bot needs an always-on worker host.
