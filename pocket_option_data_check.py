import asyncio
import math
import os
import sys

from BinaryOptionsToolsV2.pocketoption import PocketOptionAsync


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
        # Never print exception text: some broker libraries include connection details.
        print(f"RESULT: CONNECTION_OR_DATA_ERROR ({type(exc).__name__})")
        return 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
