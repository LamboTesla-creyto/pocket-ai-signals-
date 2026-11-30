
from signal_engine import generate_signal


def scan_assets(market_data):
    results = []

    for market, timeframes in market_data.items():
        for timeframe, assets in timeframes.items():
            for asset, prices in assets.items():

                try:
                    analysis = generate_signal(prices)

                    signal = analysis["signal"]

                    if signal in ("CALL", "PUT"):
                        results.append({
                            "market": market,
                            "timeframe": timeframe,
                            "asset": asset,
                            "signal": signal,
                            "confidence": analysis["confidence"],
                            "reason": analysis["reason"]
                        })

                except (ValueError, TypeError, KeyError):
                    continue

    results.sort(
        key=lambda item: item["confidence"],
        reverse=True
    )

    return results


def format_scan_results(results):
    if not results:
        return "🔍 Հարմար ազդանշաններ դեռ չեն գտնվել։"

    message = "🤖 POCKET AI SCANNER\n\n"

    for item in results[:10]:
        message += (
            f"📊 {item['asset']}\n"
            f"🌐 Շուկա՝ {item['market']}\n"
            f"⏱ Ժամանակ՝ {item['timeframe']}\n"
            f"🎯 Ազդանշան՝ {item['signal']}\n"
            f"📈 Գնահատական՝ {item['confidence']}%\n"
            f"🧠 {item['reason']}\n\n"
        )

    return message
