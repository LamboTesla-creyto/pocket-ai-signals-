
def calculate_ema(prices, period):
    if len(prices) < period:
        return None

    multiplier = 2 / (period + 1)
    ema = sum(prices[:period]) / period

    for price in prices[period:]:
        ema = (price - ema) * multiplier + ema

    return ema


def calculate_macd(prices):
    if len(prices) < 35:
        return None

    ema12 = calculate_ema(prices, 12)
    ema26 = calculate_ema(prices, 26)

    if ema12 is None or ema26 is None:
        return None

    macd_line = ema12 - ema26

    return {
        "macd": macd_line,
        "ema12": ema12,
        "ema26": ema26,
    }
