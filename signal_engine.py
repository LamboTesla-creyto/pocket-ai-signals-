
import math

from macd import calculate_macd


def calculate_ema(prices, period):
    if len(prices) < period:
        return None

    multiplier = 2 / (period + 1)
    ema = sum(prices[:period]) / period

    for price in prices[period:]:
        ema = (price - ema) * multiplier + ema

    return ema


def calculate_rsi(prices, period=14):
    if len(prices) <= period:
        return None

    changes = [
        prices[i] - prices[i - 1]
        for i in range(1, len(prices))
    ]

    gains = [max(change, 0) for change in changes]
    losses = [max(-change, 0) for change in changes]

    avg_gain = sum(gains[:period]) / period
    avg_loss = sum(losses[:period]) / period

    for i in range(period, len(changes)):
        avg_gain = (
            avg_gain * (period - 1) + gains[i]
        ) / period

        avg_loss = (
            avg_loss * (period - 1) + losses[i]
        ) / period

    if avg_loss == 0:
        return 100.0 if avg_gain > 0 else 50.0

    rs = avg_gain / avg_loss
    return 100 - (100 / (1 + rs))


def generate_signal(prices):
    if not isinstance(prices, (list, tuple)):
        return {
            "signal": "WAIT",
            "confidence": 0,
            "reason": "Invalid price data"
        }

    try:
        prices = [float(price) for price in prices]
    except (TypeError, ValueError):
        return {
            "signal": "WAIT",
            "confidence": 0,
            "reason": "Invalid price values"
        }

    if any(
        not math.isfinite(price) or price <= 0
        for price in prices
    ):
        return {
            "signal": "WAIT",
            "confidence": 0,
            "reason": "Invalid price values"
        }

    if len(prices) < 50:
        return {
            "signal": "WAIT",
            "confidence": 0,
            "reason": "Not enough market data"
        }

    rsi = calculate_rsi(prices)
    ema9 = calculate_ema(prices, 9)
    ema21 = calculate_ema(prices, 21)
    macd = calculate_macd(prices)

    if (
        rsi is None
        or ema9 is None
        or ema21 is None
        or macd is None
    ):
        return {
            "signal": "WAIT",
            "confidence": 0,
            "reason": "Indicators unavailable"
        }

    bullish = 0
    bearish = 0
    reasons = []

    if ema9 > ema21:
        bullish += 1
        reasons.append("EMA bullish")
    elif ema9 < ema21:
        bearish += 1
        reasons.append("EMA bearish")

    if macd["macd"] > 0:
        bullish += 1
        reasons.append("MACD bullish")
    elif macd["macd"] < 0:
        bearish += 1
        reasons.append("MACD bearish")

    if rsi > 50:
        bullish += 1
        reasons.append("RSI bullish")
    elif rsi < 50:
        bearish += 1
        reasons.append("RSI bearish")

    if bullish > bearish:
        signal = "CALL"
        confidence = round(bullish / 3 * 100)
    elif bearish > bullish:
        signal = "PUT"
        confidence = round(bearish / 3 * 100)
    else:
        signal = "WAIT"
        confidence = 0

    return {
        "signal": signal,
        "confidence": confidence,
        "reason": ", ".join(reasons) or "No clear direction"
    }

