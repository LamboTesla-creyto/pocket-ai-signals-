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
    changes = [prices[i] - prices[i - 1] for i in range(1, len(prices))]
    gains = [max(change, 0) for change in changes]
    losses = [max(-change, 0) for change in changes]
    avg_gain = sum(gains[:period]) / period
    avg_loss = sum(losses[:period]) / period
    for i in range(period, len(changes)):
        avg_gain = (avg_gain * (period - 1) + gains[i]) / period
        avg_loss = (avg_loss * (period - 1) + losses[i]) / period
    if avg_loss == 0:
        return 100.0 if avg_gain > 0 else 50.0
    if avg_gain == 0:
        return 0.0
    rs = avg_gain / avg_loss
    return 100 - (100 / (1 + rs))


def _field(item, name):
    if isinstance(item, dict):
        return item.get(name)
    return getattr(item, name, None)


def _normalise_candles(data):
    if not isinstance(data, (list, tuple)):
        raise ValueError("Market data must be a list")
    closes, candles = [], []
    for item in data:
        if isinstance(item, (int, float, str)):
            close = float(item)
            candle = {"open": None, "high": close, "low": close, "close": close}
        else:
            close = float(_field(item, "close"))
            open_price = _field(item, "open")
            high = _field(item, "high")
            low = _field(item, "low")
            candle = {
                "open": float(open_price) if open_price is not None else None,
                "high": float(high) if high is not None else close,
                "low": float(low) if low is not None else close,
                "close": close,
            }
        values = [candle["close"], candle["high"], candle["low"]]
        if candle["open"] is not None:
            values.append(candle["open"])
        if any(not math.isfinite(value) or value <= 0 for value in values):
            raise ValueError("Invalid candle values")
        if candle["high"] < max(candle["low"], candle["close"], candle["open"] or 0):
            raise ValueError("Invalid candle high")
        if candle["low"] > min(candle["close"], candle["open"] or candle["close"]):
            raise ValueError("Invalid candle low")
        closes.append(close)
        candles.append(candle)
    return closes, candles


def _atr_percent(candles, closes, period=14):
    ranges = []
    for index in range(1, len(candles)):
        candle = candles[index]
        previous_close = closes[index - 1]
        ranges.append(max(
            candle["high"] - candle["low"],
            abs(candle["high"] - previous_close),
            abs(candle["low"] - previous_close),
        ))
    if not ranges:
        return 0.0
    atr = sum(ranges[-period:]) / min(period, len(ranges))
    return (atr / closes[-1]) * 100 if closes[-1] else 0.0


def generate_signal(prices):
    empty = {"signal": "WAIT", "confidence": 0, "reason": "No clear direction"}
    try:
        closes, candles = _normalise_candles(prices)
    except (TypeError, ValueError, OverflowError):
        return {**empty, "reason": "Invalid market data"}

    if len(closes) < 50:
        return {**empty, "reason": "Not enough market data"}

    rsi = calculate_rsi(closes)
    ema9 = calculate_ema(closes, 9)
    ema21 = calculate_ema(closes, 21)
    ema50 = calculate_ema(closes, 50)
    macd = calculate_macd(closes)
    if None in (rsi, ema9, ema21, ema50, macd):
        return {**empty, "reason": "Indicators unavailable"}

    scores = {"CALL": 0, "PUT": 0}
    reasons = []

    if ema9 > ema21 > ema50:
        scores["CALL"] += 25
        reasons.append("EMA 9/21/50 bullish")
    elif ema9 < ema21 < ema50:
        scores["PUT"] += 25
        reasons.append("EMA 9/21/50 bearish")

    if rsi >= 52:
        scores["CALL"] += 15
        reasons.append("RSI bullish")
    elif rsi <= 48:
        scores["PUT"] += 15
        reasons.append("RSI bearish")

    if macd["macd"] > 0:
        scores["CALL"] += 20
        reasons.append("MACD bullish")
    elif macd["macd"] < 0:
        scores["PUT"] += 20
        reasons.append("MACD bearish")

    recent = candles[-3:]
    if all(c["close"] > c["open"] for c in recent if c["open"] is not None) and all(c["open"] is not None for c in recent):
        scores["CALL"] += 20
        reasons.append("3-candle bullish confirmation")
    elif all(c["close"] < c["open"] for c in recent if c["open"] is not None) and all(c["open"] is not None for c in recent):
        scores["PUT"] += 20
        reasons.append("3-candle bearish confirmation")
    elif all(closes[i] > closes[i - 1] for i in range(len(closes) - 3, len(closes))):
        scores["CALL"] += 20
        reasons.append("Bullish momentum confirmation")
    elif all(closes[i] < closes[i - 1] for i in range(len(closes) - 3, len(closes))):
        scores["PUT"] += 20
        reasons.append("Bearish momentum confirmation")

    previous = candles[-21:-1]
    resistance = max(c["high"] for c in previous)
    support = min(c["low"] for c in previous)
    if closes[-1] > resistance:
        scores["CALL"] += 10
        reasons.append("Resistance breakout")
    elif closes[-1] < support:
        scores["PUT"] += 10
        reasons.append("Support breakdown")

    atr_pct = _atr_percent(candles, closes)
    if 0.015 <= atr_pct <= 1.5:
        scores["CALL" if scores["CALL"] > scores["PUT"] else "PUT"] += 10
        reasons.append("ATR volatility suitable")
    else:
        reasons.append("ATR volatility filter")

    direction = max(scores, key=scores.get)
    confidence = scores[direction]
    other = "PUT" if direction == "CALL" else "CALL"
    if confidence < 80 or confidence - scores[other] < 20:
        return {
            "signal": "WAIT",
            "confidence": confidence,
            "reason": " | ".join(reasons) or "Filters do not agree",
            "scores": scores,
            "rsi": round(rsi, 2),
            "atr_percent": round(atr_pct, 4),
        }

    return {
        "signal": direction,
        "confidence": confidence,
        "reason": " | ".join(reasons),
        "scores": scores,
        "rsi": round(rsi, 2),
        "atr_percent": round(atr_pct, 4),
    }
