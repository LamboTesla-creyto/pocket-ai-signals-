import asyncio
import math
import os
import re
import sys

from BinaryOptionsToolsV2.pocketoption import PocketOptionAsync


def safe_error_message(exc, ssid):
    message = str(exc).replace(ssid, "[REDACTED]") if ssid else str(exc)
    message = re.sub(
        r"(?i)(session|ssid|token|authorization)([=: ]+)[^,\\s]+",
        r"\\1\\2[REDACTED]",
        message,
    )
    message = re.sub(r"(?<![A-Za-z0-9])[A-Za-z0-9_./+=-]{40,}", "[REDACTED]", message)
    return message[:240] or "No safe error details available"


async def main():
    ssid = os.getenv("POCKET_OPTION_SSID", "").strip()
    asset = os.getenv("POCKET_OPTION_ASSET", "EURUSD_otc").strip()

    if not ssid:
        print("RESULT: POCKET_OPTION_SSID secret is missing")
        return 2
    if not asset or len(asset) > 40:
        print("RESULT: POCKET_OPTION_ASSET is invalid")
        return 2

    try:
        async with PocketOptionAsync(ssid=ssid) as client:
            # The client documentation recommends allowing connection initialization.
            await asyncio.sleep(3)
            all_ok = True
            for period, label in ((60, "M1"), (180, "M3")):
                candles = await client.candles(asset, period, count=60)
                valid = []
                for candle in candles or []:
                    try:
                        close = float(candle["close"])
                        if math.isfinite(close) and close > 0:
                            valid.append(candle)
                    except (KeyError, TypeError, ValueError):
                        continue

                count = len(valid)
                print(f"{label}: received {count} valid candles for {asset}")
                if count < 50:
                    all_ok = False

            if all_ok:
                print("RESULT: READ_ONLY_OTC_DATA_OK")
                return 0

            print("RESULT: INSUFFICIENT_CANDLES")
            return 1
    except Exception as exc:
        print(f"RESULT: {type(exc).__name__}: {safe_error_message(exc, ssid)}")
        return 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
