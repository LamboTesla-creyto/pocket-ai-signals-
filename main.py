import logging
import os

from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes, MessageHandler, filters

from image_analysis import analyze_chart_photo

from market_data import load_market_data, market_status
from scanner import scan_assets, format_scan_results
from feedback import (
    record_signals, record_result, get_stats, subscribe_chat, list_chat_ids
)

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)
TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
AUTO_SCAN_HOURS = 8


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    subscribe_chat(update.effective_chat.id)
    context.application.bot_data.setdefault("chat_ids", set()).add(
        update.effective_chat.id
    )
    await update.message.reply_text(
        "🤖 Pocket AI Signals Bot\n"
        "📊 OTC | ⏱ M1 / M3\n"
        "🖼 Ուղարկիր գրաֆիկի screenshot-ը՝ AI վերլուծության համար։\n"
        "🔄 Ավտոմատ սկան՝ 8 ժամը մեկ\n\n"
        "/scan - Սկանավորել հիմա\n"
        "/result WIN կամ LOSS - Գնահատել վերջին ազդանշանը\n"
        "/stats - Արդյունքների վիճակագրություն\n"
        "/status - Կարգավիճակ\n/help - Օգնություն"
    )


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "/start - Միանալ ազդանշաններին\n"
        "/scan - Սկանավորել հիմա\n"
        "/result WIN կամ LOSS - Գրանցել արդյունքը\n"
        "/stats - Ճշտության վիճակագրություն\n"
        "/status - Բոտի կարգավիճակ\n\n"
        "🖼 Ուղարկիր Pocket Option-ի գրաֆիկի screenshot-ը՝ AI վերլուծության համար։"
    )


async def status(update: Update, context: ContextTypes.DEFAULT_TYPE):
    info = market_status()
    await update.message.reply_text(
        "🤖 POCKET AI STATUS\n"
        "🟢 Telegram՝ աշխատում է\n"
        f"🌐 OTC՝ {info['otc']}\n"
        f"📈 Զույգ՝ {info['symbol']}\n"
        f"🧠 Նկարի AI՝ {'միացված է' if os.getenv('OPENAI_API_KEY') else 'OPENAI_API_KEY չկա'}\n"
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
            return
        results = scan_assets(data)
        record_signals(update.effective_chat.id, results)
        await update.message.reply_text(format_scan_results(results))
    except Exception:
        logging.exception("Manual scan failed")
        await update.message.reply_text("❌ Սկանավորման սխալ։")


async def result_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args or context.args[0].upper() not in ("WIN", "LOSS"):
        await update.message.reply_text("Օգտագործիր՝ /result WIN կամ /result LOSS")
        return
    saved = record_result(update.effective_chat.id, context.args[0])
    if saved:
        await update.message.reply_text("✅ Արդյունքը գրանցվեց։ Շնորհակալություն։")
    else:
        await update.message.reply_text("Չկա չգնահատված ազդանշան։ Նախ օգտագործիր /scan։")


async def stats_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    stats = get_stats(update.effective_chat.id)
    await update.message.reply_text(
        "📊 POCKET AI STATISTICS\n"
        f"✅ WIN՝ {stats['wins']}\n"
        f"❌ LOSS՝ {stats['losses']}\n"
        f"⏳ Չգնահատված՝ {stats['pending']}\n"
        f"🎯 Ճշտություն՝ {stats['win_rate']}% ({stats['total']} գնահատված)"
    )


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
                record_signals(chat_id, results)
            except Exception:
                logging.exception("Signal delivery failed")
    except Exception:
        logging.exception("Automatic scan failed")


def main():
    if not TOKEN:
        raise RuntimeError("TELEGRAM_BOT_TOKEN environment variable is missing")
    # Screenshot AI can run without market-data API credentials.
    # /scan reports unavailable OTC data when the provider key is missing.
    app = Application.builder().token(TOKEN).build()
    app.bot_data["chat_ids"] = set(list_chat_ids())
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CommandHandler("status", status))
    app.add_handler(CommandHandler("scan", scan_command))
    app.add_handler(CommandHandler("result", result_command))
    app.add_handler(CommandHandler("stats", stats_command))
    app.add_handler(MessageHandler(filters.PHOTO, analyze_chart_photo))
    app.job_queue.run_repeating(
        automatic_scan, interval=AUTO_SCAN_HOURS * 3600,
        first=60, name="otc_auto_scan"
    )
    logging.info("Pocket AI Signals Bot started")
    app.run_polling()


if __name__ == "__main__":
    main()
