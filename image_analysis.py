import base64
import logging
import os

from openai import AsyncOpenAI
from telegram import Update
from telegram.ext import ContextTypes

MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")

SYSTEM_PROMPT = """Դու Pocket Option գրաֆիկի նկարների տեխնիկական վերլուծիչ ես։
Մի հորինիր գներ կամ ցուցիչների արժեքներ։ Օգտագործիր միայն նկարում տեսանելի
տեղեկությունը։ Գնահատիր միտումը, վերջին մոմերը, աջակցությունն ու դիմադրությունը,
իսկ EMA/RSI/MACD-ը՝ միայն եթե տեսանելի են։
Պատասխանիր հայերեն՝ այս ձևաչափով.
ՈւՂՂՈՒԹՅՈՒՆ՝ CALL / PUT / WAIT
ԺԱՄԿԵՏ՝ M1 / M3 / անհայտ
ՀԻՄՆԱՎՈՐՈՒՄ՝ մինչև 3 կարճ կետ
ԳՆԱՀԱՏՈՒՄ՝ ցածր / միջին / բարձր
Եթե գրաֆիկը անհստակ է կամ բավարար հաստատում չկա, ընտրիր WAIT։
Գնահատումը շահելու հավանականություն չէ։ Երբեք մի երաշխավորիր շահույթ։
"""


async def analyze_chart_photo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        await update.message.reply_text(
            "⚠️ AI նկարի վերլուծությունը միացնելու համար սերվերի Secrets-ում "
            "ավելացրու OPENAI_API_KEY։"
        )
        return

    await update.message.reply_text("🧠 Նայում եմ գրաֆիկը...")
    try:
        photo = update.message.photo[-1]
        tg_file = await context.bot.get_file(photo.file_id)
        raw = await tg_file.download_as_bytearray()
        encoded = base64.b64encode(bytes(raw)).decode("ascii")

        client = AsyncOpenAI(api_key=api_key)
        result = await client.chat.completions.create(
            model=MODEL,
            temperature=0.1,
            max_tokens=300,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": [
                    {"type": "text", "text":
                     "Վերլուծիր այս Pocket Option chart-ը և ասա հաջորդ մոմի հնարավոր ուղղությունը։"},
                    {"type": "image_url", "image_url": {
                        "url": f"data:image/jpeg;base64,{encoded}",
                        "detail": "high"
                    }}
                ]}
            ]
        )
        answer = result.choices[0].message.content or "WAIT՝ հնարավոր չէ որոշել։"
        await update.message.reply_text(
            "📊 POCKET OPTION — AI ՎԵՐԼՈՒԾՈՒԹՅՈՒՆ\n\n"
            + answer
            + "\n\n⚠️ Սա screenshot-ի հիման վրա գնահատում է, ոչ երաշխավորված ազդանշան։ "
              "Սկզբում փորձարկիր demo հաշվով։"
        )
    except Exception:
        logging.exception("Chart image analysis failed")
        await update.message.reply_text(
            "❌ Չկարողացա վերլուծել նկարը։ Ուղարկիր ավելի հստակ screenshot։"
        )
