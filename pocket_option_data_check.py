import asyncio
import json
import math
import os
import re
import sys

from BinaryOptionsToolsV2.pocketoption import PocketOptionAsync


def validate_ssid(ssid):
    if not ssid.startswith("42["):
        return "INVALID_FORMAT: expected Socket.IO auth frame beginning with 42["
    try:
        payload = json.loads(ssid[2:])
    except json.JSONDecodeError as exc:
        return f"INVALID_JSON: auth frame JSON is malformed (line {exc.lineno}, column {exc.colno})"
    if not isinstance(payload, list) or len(payload) < 2:
        return "INVALID_STRUCTURE: expected [event, auth_object]"
    if payload[0] != "auth":
        return "INVALID_EVENT: expected auth event"
    auth = payload[1]
    if not isinstance(auth, dict):
        return "INVALID_AUTH: second array item must be an object"
    missing = [key for key in ("session", "uid") if key not in auth]
    if missing:
        return "INCOMPLETE_AUTH: missing " + ", ".join(missing)
    if not str(auth.get("session", "")):
        return "EMPTY_SESSION: session field is empty"
    try:
        if int(auth["uid"]) <= 0:
            return "INVALID_UID: uid must be positive"
    except (TypeError, ValueError):
        return "INVALID_UID: uid must be numeric"
    return "SSID_FORMAT_OK"


def safe_error_message(exc, ssid):
    message = str(exc).replace(ssid, "[REDACTED]") if ssid else str(exc)
    message = re.sub(
        r"(?i)(session|ssid|token|authorization)([=: ]+)[^,\\s]+",
        lambda match: match.group(1) + match.group(2) + "[REDACTED]",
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

    validation = validate_ssid(ssid)
    print(f"SSID CHECK: {validation}")
    if validation != "SSID_FORMAT_OK":
        print("RESULT: SSID_FORMAT_INVALID; refresh the session from Pocket Option and save the complete auth frame as the secret")
        return 1

    try:
        async with PocketOptionAsync(ssid=ssid) as client:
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
