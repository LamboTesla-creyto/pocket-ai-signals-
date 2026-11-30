
import os
import logging
from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    ContextTypes,
)

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)

TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")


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

    changes = [
        prices[i] - prices[i - 1]
        for i in range(1, len(prices))
    ]

    gains = [max(x, 0) for x in changes]
    losses = [max(-x, 0) for x in changes]

    avg_gain = sum(gains[:period]) / period
    avg_loss = sum(losses[:period]) / period

    for i in range(period, len(changes)):
        avg_gain = (
            avg_gain * (period - 1) + gains[i]
        ) / period

        avg_loss = (
            avg_loss * (period - 1) + losses[i]
        ) / period

    if avg_loss == 0:
        return 100

    rs = avg_gain / avg_loss
    return 100 - (100 / (1 + rs))


def analyze_market(prices):
    if len(prices) < 35:
        return "Անհրաժեշտ է առնվազն 35 գնի տվյալ։"

    rsi = calculate_rsi(prices)
    ema9 = calculate_ema(prices, 9)
    ema21 = calculate_ema(prices, 21)

    if rsi is None or ema9 is None or ema21 is None:
        return "Տվյալները բավարար չեն։"

    if rsi < 30 and ema9 > ema21:
        signal = "CALL ⬆️"
    elif rsi > 70 and ema9 < ema21:
        signal = "PUT ⬇️"
    else:
        signal = "ՍՊԱՍԵԼ ⏳"

    return (
        f"📊 RSI: {rsi:.2f}\n"
        f"EMA 9: {ema9:.6f}\n"
        f"EMA 21: {ema21:.6f}\n\n"
        f"🎯 Վերլուծության արդյունք: {signal}\n"
        f"⚠️ Սա երաշխավորված կանխատեսում չէ։"
    )


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "🤖 Բարի գալուստ Pocket AI Signals Bot!\n\n"
        "📊 Շուկաներ՝ OTC / NORMAL\n"
        "⏱ Ժամանակահատվածներ՝ M1 / M3\n\n"
        "Օգտագործիր /help հրամանը։\n\n"
        "Նշում՝ իրական շուկայական տվյալների կապը "
        "դեռ պետք է ավելացվի։"
    )


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "📌 Հրամաններ\n\n"
        "/start - Սկսել\n"
        "/help - Օգնություն\n"
        "/status - Բոտի կարգավիճակ\n\n"
        "Իրական ազդանշանները հասանելի կլինեն "
        "շուկայական տվյալների աղբյուրի միացումից հետո։"
    )


async def status(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "🟢 Telegram բոտը աշխատում է։\n"
        "📡 Շուկայական տվյալներ՝ միացված չեն։\n"
        "🧠 RSI / EMA վերլուծության մոդուլ՝ պատրաստ։"
    )



async def scan_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    from market_data import market_status

    status_info = market_status()

    await update.message.reply_text(
        "🔍 POCKET AI SCANNER\n\n"
        f"🌐 NORMAL՝ {status_info['normal']}\n"
        f"🌐 OTC՝ {status_info['otc']}\n\n"
        "⏱ Ժամանակահատվածներ՝ M1 / M3\n\n"
        "⚠️ Իրական սկանավորումը կաշխատի "
        "շուկայական տվյալների աղբյուրը միացնելուց հետո։"
    )


def main():
    if not TOKEN:
        raise RuntimeError(
            "TELEGRAM_BOT_TOKEN environment variable is missing"
        )

    app = Application.builder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CommandHandler("status", status))
    app.add_handler(CommandHandler("scan", scan_command))

    print("Pocket AI Signals Bot started!")
    app.run_polling()


if __name__ == "__main__":
    main()

