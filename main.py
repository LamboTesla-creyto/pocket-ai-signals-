
import os
import logging

from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    ContextTypes,
)

from market_data import load_market_data, market_status
from scanner import scan_assets, format_scan_results


logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)

TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "🤖 Բարի գալուստ Pocket AI Signals Bot!\n\n"
        "📊 Շուկաներ՝ OTC / NORMAL\n"
        "⏱ Ժամանակահատվածներ՝ M1 / M3\n\n"
        "Օգտագործիր /help հրամանը։\n"
        "Նշում՝ իրական շուկայական տվյալների աղբյուրը "
        "դեռ պետք է միացվի։"
    )


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "📌 Հրամաններ\n\n"
        "/start - Սկսել\n"
        "/help - Օգնություն\n"
        "/status - Բոտի կարգավիճակ\n"
        "/scan - Սկանավորել շուկաները\n\n"
        "Իրական ազդանշանները հասանելի կլինեն "
        "տվյալների աղբյուրը միացնելուց հետո։"
    )


async def status(update: Update, context: ContextTypes.DEFAULT_TYPE):
    info = market_status()

    await update.message.reply_text(
        "🤖 POCKET AI STATUS\n\n"
        "🟢 Telegram բոտ՝ աշխատում է\n"
        f"🌐 NORMAL՝ {info['normal']}\n"
        f"🌐 OTC՝ {info['otc']}\n"
        "⏱ M1 / M3՝ նախատեսված են"
    )


async def scan_command(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    await update.message.reply_text(
        "🔍 Սկսում եմ շուկաների սկանավորումը..."
    )

    try:
        market_data = load_market_data()
        results = scan_assets(market_data)
        message = format_scan_results(results)

        if not market_data:
            message = (
                "⚠️ Շուկայական տվյալների աղբյուրը միացված չէ։\n\n"
                "Իրական սկանավորումը դեռ հնարավոր չէ։"
            )

        await update.message.reply_text(message)

    except Exception:
        logging.exception("Market scan failed")
        await update.message.reply_text(
            "❌ Սկանավորման ընթացքում սխալ առաջացավ։"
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


