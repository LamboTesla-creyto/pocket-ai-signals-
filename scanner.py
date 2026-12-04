from signal_engine import generate_signal
from config import MIN_CONFIDENCE
from feedback import performance_filter_allows


def scan_assets(market_data):
    results = []
    if not isinstance(market_data, dict):
        return results

    for market, timeframes in market_data.items():
        if not isinstance(timeframes, dict):
            continue
        for timeframe, assets in timeframes.items():
            if not isinstance(assets, dict):
                continue
            for asset, candles in assets.items():
                try:
                    analysis = generate_signal(candles)
                    signal = analysis["signal"]
                    confidence = analysis["confidence"]
                    if (
                        signal in ("CALL", "PUT")
                        and confidence >= MIN_CONFIDENCE
                        and performance_filter_allows(asset, timeframe)
                    ):
                        results.append({
                            "market": market,
                            "timeframe": timeframe,
                            "asset": asset,
                            "signal": signal,
                            "confidence": confidence,
                            "reason": analysis["reason"],
                        })
                except (ValueError, TypeError, KeyError):
                    continue

    results.sort(key=lambda item: item["confidence"], reverse=True)
    return results


def format_scan_results(results):
    if not results:
        return (
            "🔍 POCKET AI SCANNER\n\n"
            "Հարմար ազդանշաններ դեռ չեն գտնվել։\n"
            f"Նվազագույն գնահատական՝ {MIN_CONFIDENCE}/100"
        )

    message = "🤖 POCKET AI SCANNER\n\n"
    for item in results[:10]:
        message += (
            f"📊 {item['asset']}\n"
            f"🌐 Շուկա՝ {item['market']}\n"
            f"⏱ Ժամանակ՝ {item['timeframe']}\n"
            f"🎯 Ազդանշան՝ {item['signal']}\n"
            f"📈 Տեխնիկական միավոր՝ {item['confidence']}/100\n"
            f"🧠 {item['reason']}\n\n"
        )
    return message
