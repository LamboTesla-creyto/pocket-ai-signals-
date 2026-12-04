import asyncio
import logging
import os

from google import genai
from google.genai import types
from telegram import Update
from telegram.ext import ContextTypes

MODEL = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")

SYSTEM_PROMPT = """Դու Pocket Option գրաֆիկի նկարների տեխնիկական վերլուծիչ ես։
Մի հորինիր գներ կամ ցուցիչների արժեքներ։ Օգտագործիր միայն նկարում տեսանելի
տեղեկությունը։ Գնահատիր միտումը, վերջին մոմերը, աջակցությունն ու դիմադրությունը,
իսկ EMA/RSI/MACD-ը՝ միայն եթե տեսանելի են։
Պատասխանիր հայերեն՝ այս ձևաչափով.
ՈՒՂՂՈՒԹՅՈՒՆ՝ CALL / PUT / WAIT
ԺԱՄԿԵՏ՝ M1 / M3 / անհայտ
ՀԻՄՆԱՎՈՐՈՒՄ՝ մինչև 3 կարճ կետ
ԳՆԱՀԱՏՈՒՄ՝ ցածր / միջին / բարձր
Եթե գրաֆիկը անհստակ է կամ բավարար հաստատում չկա, ընտրիր WAIT։
Գնահատումը շահելու հավանականություն չէ։ Երբեք մի երաշխավորիր շահույթ։
"""


async def analyze_chart_photo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        await update.message.reply_text(
            "⚠️ Gemini API բանալին բացակայում է։ Ավելացրու GEMINI_API_KEY-ը GitHub Secrets-ում։"
        )
        return

    await update.message.reply_text("🧠 Նայում եմ գրաֆիկը...")
    try:
        message = update.message
        if message.photo:
            media = message.photo[-1]
            mime_type = "image/jpeg"
        elif message.document and message.document.mime_type and message.document.mime_type.startswith("image/"):
            media = message.document
            mime_type = message.document.mime_type
        else:
            await message.reply_text("Ուղարկիր screenshot-ը որպես նկար՝ JPG կամ PNG։")
            return

        tg_file = await context.bot.get_file(media.file_id)
        raw = await tg_file.download_as_bytearray()
        image_part = types.Part.from_bytes(data=bytes(raw), mime_type=mime_type)

        client = genai.Client(api_key=api_key)
        response = await asyncio.to_thread(
            client.models.generate_content,
            model=MODEL,
            contents=[
                SYSTEM_PROMPT + "\nՎերլուծիր այս Pocket Option chart-ը և ասա հաջորդ մոմի հնարավոր ուղղությունը։",
                image_part,
            ],
            config=types.GenerateContentConfig(temperature=0.1, max_output_tokens=300),
        )
        answer = response.text or "WAIT՝ հնարավոր չէ որոշել։"
        await message.reply_text(
            "📊 POCKET OPTION — AI ՎԵՐԼՈՒԾՈՒԹՅՈՒՆ\n\n"
            + answer
            + "\n\n⚠️ Սա screenshot-ի հիման վրա գնահատում է, ոչ երաշխավորված ազդանշան։ "
              "Սկզբում փորձարկիր demo հաշվով։"
        )
    except Exception as exc:
        logging.exception("Gemini chart image analysis failed")
        error_text = str(exc).lower()
        if "quota" in error_text or "resource_exhausted" in error_text or "429" in error_text:
            diagnostic = "Gemini-ի անվճար հարցումների սահմանաչափը ժամանակավորապես սպառվել է։ Փորձիր ավելի ուշ։"
        elif "api key" in error_text or "unauthenticated" in error_text or "403" in error_text or "401" in error_text:
            diagnostic = "Gemini API բանալին սխալ է կամ հասանելիություն չունի։ Ստուգիր GEMINI_API_KEY Secret-ը։"
        else:
            diagnostic = f"Gemini-ի տեխնիկական սխալ՝ {type(exc).__name__}։"
        await update.message.reply_text("❌ " + diagnostic)
