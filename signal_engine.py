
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

    if None in (rsi, ema9, ema21, macd):
        return {
            "signal": "WAIT",
            "confidence": 0,
            "reason": "Indicators unavailable"
        }

    score = 0
    reasons = []

    if ema9 > ema21:
        score += 1
        reasons.append("EMA bullish")

    if macd["macd"] > 0:
        score += 1
        reasons.append("MACD bullish")

    if rsi > 50:
        score += 1
        reasons.append("RSI bullish")

    if score == 3:
        signal = "CALL"
    elif score == 0:
        signal = "PUT"
    else:
        signal = "WAIT"

    confidence = round(score / 3 * 100)

    return {
        "signal": signal,
        "confidence": confidence,
        "reason": ", ".join(reasons) or "No clear direction"
    }
