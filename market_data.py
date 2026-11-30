
import time
from dataclasses import dataclass
from typing import Optional


@dataclass
class Candle:
    timestamp: int
    open: float
    high: float
    low: float
    close: float
    volume: Optional[float] = None


class MarketDataValidator:

    @staticmethod
    def validate(candles, timeframe_seconds):
        if not isinstance(candles, (list, tuple)):
            raise ValueError("Candles must be a list")

        if len(candles) < 50:
            raise ValueError("Not enough candles")

        if timeframe_seconds not in (60, 180):
            raise ValueError("Unsupported timeframe")

        for candle in candles:
            values = [
                candle.open,
                candle.high,
                candle.low,
                candle.close
            ]

            if any(value <= 0 for value in values):
                raise ValueError("Invalid price")

            if candle.high < max(candle.open, candle.close):
                raise ValueError("Invalid candle high")

            if candle.low > min(candle.open, candle.close):
                raise ValueError("Invalid candle low")

            if candle.high < candle.low:
                raise ValueError("Invalid candle range")

        for previous, current in zip(candles, candles[1:]):
            if current.timestamp <= previous.timestamp:
                raise ValueError("Invalid candle timestamps")

            if (
                current.timestamp - previous.timestamp
                != timeframe_seconds
            ):
                raise ValueError("Missing candles")

        return True


def get_market_settings():
    return {
        "NORMAL": {
            "enabled": True,
            "timeframes": [60, 180]
        },
        "OTC": {
            "enabled": True,
            "timeframes": [60, 180]
        }
    }


def load_market_data():
    """
    Market data provider will be connected here.
    Returns an empty dictionary until a real provider is configured.
    """
    return {}


def market_status():
    return {
        "normal": "WAITING_FOR_DATA_SOURCE",
        "otc": "WAITING_FOR_DATA_SOURCE",
        "updated_at": int(time.time())
    }

