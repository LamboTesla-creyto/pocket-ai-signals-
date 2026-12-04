import logging
import os

from telegram import Update
from telegram.ext import (
    Application, CommandHandler, ContextTypes, MessageHandler, filters
)

from image_analysis import analyze_chart_photo

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "🤖 Pocket AI Screenshot Bot\n"
        "🖼 Ուղարկիր Pocket Option-ի գրաֆիկի screenshot-ը։\n"
        "Ես կնայեմ նկարը և կպատասխանեմ CALL / PUT / WAIT՝ հայերեն։\n\n"
        "/status - Բոտի կարգավիճակ\n"
        "/help - Օգնություն"
    )


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "📷 Ուղարկիր Pocket Option-ի հստակ screenshot՝ AI վերլուծության համար։\n"
        "Նկարում ցանկալի է երևան ակտիվի անունը, M1 կամ M3 ժամկետը և մոմերը։\n"
        "Բոտը չի սկանավորում OTC զույգեր և գործարքներ չի կատարում։"
    )


async def status(update: Update, context: ContextTypes.DEFAULT_TYPE):
    ai_ready = bool(os.getenv("GEMINI_API_KEY"))
    await update.message.reply_text(
        "🤖 POCKET AI STATUS\n"
        "🟢 Telegram՝ աշխատում է\n"
        "🖼 Ռեժիմ՝ միայն screenshot-ի վերլուծություն\n"
        f"🧠 Նկարի AI՝ {'Gemini միացված է' if ai_ready else 'GEMINI_API_KEY չկա'}\n"
        "⏱ Աջակցվող ժամկետներ՝ M1 / M3 (եթե նկարում տեսանելի են)"
    )


def main():
    if not TOKEN:
        raise RuntimeError("TELEGRAM_BOT_TOKEN environment variable is missing")

    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CommandHandler("status", status))
    app.add_handler(MessageHandler(filters.PHOTO | filters.Document.IMAGE, analyze_chart_photo))

    logging.info("Pocket AI Screenshot Bot started")
    app.run_polling()


if __name__ == "__main__":
    main()
