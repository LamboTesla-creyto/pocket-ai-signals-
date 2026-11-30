from main import calculate_rsi, calculate_ema
from macd import calculate_macd


def generate_signal(prices):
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

    if rsi is None or ema9 is None or ema21 is None or macd is None:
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

    if bullish >= 2 and bullish > bearish:
        signal = "CALL"
        confidence = round(bullish / 3 * 100)
    elif bearish >= 2 and bearish > bullish:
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
