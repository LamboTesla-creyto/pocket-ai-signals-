import os

BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")

MARKETS = ["OTC", "NORMAL"]
TIMEFRAMES = ["M1", "M3"]

RSI_PERIOD = 14
EMA_FAST = 9
EMA_SLOW = 21

# This is a technical score, not a win probability.
MIN_CONFIDENCE = 80
MAX_SIGNALS_PER_HOUR = 10
