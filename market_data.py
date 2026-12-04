import logging
import math
import os
import time

logger = logging.getLogger(__name__)
_client = None
_symbol = None
_cache = None
_cache_time = 0
_last_error = None


def _provider():
    global _client, _symbol
    if not os.getenv("OTCHARTS_API_KEY"):
        raise RuntimeError("OTCHARTS_API_KEY is missing")
    if _client is None:
        from otcharts import Client
        _client = Client()
    if _symbol is None:
        available = list(_client.symbols("otc"))
        names = [getattr(item, "symbol", None) for item in available]
        names = [name for name in names if name]
        preferred = os.getenv("OTC_SYMBOL", "EURUSD_otc")
        if preferred in names:
            _symbol = preferred
        elif names:
            _symbol = names[0]
        else:
            raise RuntimeError("No OTC symbols available to this API key")
        logger.info("OTCharts selected OTC symbol: %s", _symbol)
    return _client, _symbol


def get_market_settings():
    return {
        "OTC": {
            "enabled": True,
            "symbols_limit": 1,
            "timeframes": [60, 180],
            "automatic_interval_hours": 8,
        }
    }


def _candle_value(candle, field):
    if isinstance(candle, dict):
        return candle.get(field)
    return getattr(candle, field, None)


def load_market_data(force=False):
    global _cache, _cache_time, _last_error
    if not force and _cache is not None and time.time() - _cache_time < 600:
        return _cache
    try:
        client, symbol = _provider()
        usage = client.usage()  # Usage checks do not consume the candle quota.
        remaining = getattr(usage, "remaining", None)
        if remaining is not None and remaining < 2:
            raise RuntimeError("OTCharts request allowance is too low for M1/M3 candles")

        result = {"OTC": {"M1": {}, "M3": {}}}
        now = time.time()
        for seconds, label in ((60, "M1"), (180, "M3")):
            candles = list(client.candles("otc", symbol, tf=seconds, limit=100))
            valid = []
            for candle in candles:
                try:
                    timestamp = float(_candle_value(candle, "time"))
                    if timestamp > 1_000_000_000_000:
                        timestamp /= 1000
                    # Never analyse a candle that has not fully closed yet.
                    if timestamp + seconds > now:
                        continue
                    values = {
                        "time": timestamp,
                        "open": float(_candle_value(candle, "open")),
                        "high": float(_candle_value(candle, "high")),
                        "low": float(_candle_value(candle, "low")),
                        "close": float(_candle_value(candle, "close")),
                    }
                    numeric = [values[k] for k in ("open", "high", "low", "close")]
                    if all(math.isfinite(v) and v > 0 for v in numeric):
                        if (
                            values["high"] >= max(values["open"], values["close"], values["low"])
                            and values["low"] <= min(values["open"], values["close"], values["high"])
                        ):
                            valid.append(values)
                except (TypeError, ValueError, OverflowError):
                    continue
            valid.sort(key=lambda item: item["time"])
            if len(valid) >= 50:
                result["OTC"][label][symbol] = valid[-100:]

        if not any(result["OTC"].values()):
            raise RuntimeError("OTCharts returned fewer than 50 closed valid candles")
        _cache = result
        _cache_time = time.time()
        _last_error = None
        return result
    except Exception as exc:
        _last_error = str(exc)
        logger.exception("OTCharts request failed")
        return {}


def market_status():
    if not os.getenv("OTCHARTS_API_KEY"):
        state = "API_KEY_MISSING"
    elif _last_error:
        state = "ERROR: " + _last_error[:100]
    elif _cache is not None:
        state = "CONNECTED"
    else:
        state = "READY_NOT_TESTED"
    return {
        "normal": "DISABLED",
        "otc": state,
        "symbol": _symbol or os.getenv("OTC_SYMBOL", "EURUSD_otc"),
        "updated_at": int(_cache_time) if _cache_time else 0,
    }
