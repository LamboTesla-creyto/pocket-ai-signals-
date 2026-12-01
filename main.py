import logging
import os

from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes

from market_data import load_market_data, market_status
from scanner import scan_assets, format_scan_results

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)
TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
AUTO_SCAN_HOURS = 8


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.application.bot_data.setdefault("chat_ids", set()).add(
        update.effective_chat.id
    )
    await update.message.reply_text(
        "🤖 Pocket AI Signals Bot\n"
        "📊 OTC | ⏱ M1 / M3\n"
        "🔄 Ավտոմատ սկան՝ 8 ժամը մեկ\n\n"
        "/scan - Սկանավորել հիմա\n/status - Կարգավիճակ\n/help - Օգնություն"
    )


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "/start - Միանալ և ստանալ ազդանշաններ\n"
        "/scan - Սկանավորել հիմա\n/status - Բոտի կարգավիճակ"
    )


async def status(update: Update, context: ContextTypes.DEFAULT_TYPE):
    info = market_status()
    await update.message.reply_text(
        "🤖 POCKET AI STATUS\n"
        "🟢 Telegram՝ աշխատում է\n"
        f"🌐 OTC՝ {info['otc']}\n"
        f"📈 Զույգ՝ {info['symbol']}\n"
        "⏱ M1 / M3 | ավտոմատ՝ 8 ժամը մեկ"
    )


async def scan_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("🔍 Սկանավորում եմ OTC M1/M3...")
    try:
        data = load_market_data()
        if not data:
            await update.message.reply_text(
                "⚠️ OTC տվյալները չստացվեցին։ Ստուգիր /status։"
            )
        else:
            await update.message.reply_text(format_scan_results(scan_assets(data)))
    except Exception:
        logging.exception("Manual scan failed")
        await update.message.reply_text("❌ Սկանավորման սխալ։")


async def automatic_scan(context: ContextTypes.DEFAULT_TYPE):
    chats = context.application.bot_data.get("chat_ids", set())
    if not chats:
        return
    try:
        data = load_market_data()
        if not data:
            return
        results = scan_assets(data)
        current = tuple((x["asset"], x["timeframe"], x["signal"])
                        for x in results[:5])
        if not current or current == context.application.bot_data.get("last_signals"):
            return
        context.application.bot_data["last_signals"] = current
        message = format_scan_results(results)
        for chat_id in list(chats):
            try:
                await context.bot.send_message(chat_id=chat_id, text=message)
            except Exception:
                logging.exception("Signal delivery failed")
    except Exception:
        logging.exception("Automatic scan failed")


def main():
    if not TOKEN:
        raise RuntimeError("TELEGRAM_BOT_TOKEN environment variable is missing")
    if not os.getenv("OTCHARTS_API_KEY"):
        raise RuntimeError("OTCHARTS_API_KEY environment variable is missing")
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CommandHandler("status", status))
    app.add_handler(CommandHandler("scan", scan_command))
    # One symbol x two timeframes, three scheduled scans/day: about 180 candle calls/month.
    app.job_queue.run_repeating(
        automatic_scan, interval=AUTO_SCAN_HOURS * 3600,
        first=60, name="otc_auto_scan"
    )
    logging.info("Pocket AI Signals Bot started")
    app.run_polling()


if __name__ == "__main__":
    main()
