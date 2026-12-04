# Pocket AI Screenshot Bot

A Telegram bot that analyzes Pocket Option chart screenshots. It does not scan OTC instruments, fetch market data, or place trades.

## Use

1. Open the Telegram bot and send `/start`.
2. Send a clear chart screenshot.
3. The AI replies in Armenian with CALL / PUT / WAIT, the visible timeframe (M1/M3 when identifiable), and a short explanation.

For a useful analysis, include the asset name, timeframe, candles, and visible indicators in the screenshot. The AI must not invent hidden indicator values. If the chart is unclear, it should return WAIT.

This is a visual estimate, not a guaranteed trading signal. Test on a demo account first.

## Commands

- `/start` — start the bot.
- `/help` — screenshot instructions.
- `/status` — check whether screenshot AI is enabled.

## Environment variables

- `TELEGRAM_BOT_TOKEN` — Telegram bot token.
- `OPENAI_API_KEY` — OpenAI API key required for image analysis.
- `OPENAI_MODEL` — optional vision-capable model; defaults to `gpt-4o-mini`.

ChatGPT subscriptions do not include OpenAI API usage; API billing is separate. Keep keys in GitHub Actions secrets and never commit or share them.

## Run locally

```bash
pip install -r requirements.txt
python main.py
```

The GitHub Actions workflow starts the Telegram bot when code is pushed to `main` or when manually triggered.
