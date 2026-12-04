import asyncio
import logging
import os

from google import genai
from google.genai import types
from telegram import Update
from telegram.ext import ContextTypes

MODEL = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")

async def generate_with_timeout(client, model_name, contents, config):
    """Return control to the bot if the Gemini request hangs."""
    return await asyncio.wait_for(
        asyncio.to_thread(
            client.models.generate_content,
            model=model_name,
            contents=contents,
            config=config,
        ),
        timeout=35,
    )


SYSTEM_PROMPT = """Դու Pocket Option գրաֆիկի նկարների տեխնիկական վերլուծիչ ես։
Մի հորինիր գներ կամ ցուցիչների արժեքներ։ Օգտագործիր միայն նկարում տեսանելի
տեղեկությունը։ Գնահատիր միտումը, վերջին մոմերը, աջակցությունն ու դիմադրությունը,
իսկ EMA/RSI/MACD-ը՝ միայն եթե տեսանելի են։
Պատասխանիր հայերեն՝ այս ձևաչափով.
ՈՒՂՂՈՒԹՅՈՒՆ՝ ՎԵՐԵՎ / ՆԵՐՔԵՎ / ՍՊԱՍԵԼ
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
        request_contents = [
            SYSTEM_PROMPT + "\nՎերլուծիր այս Pocket Option chart-ը և ասա հաջորդ մոմի հնարավոր ուղղությունը։",
            image_part,
        ]
        response = None
        last_error = None
        # Gemini may temporarily return 503 ServerError when a model is overloaded.
        # Retry briefly, then fall back to the lighter Flash-Lite model.
        models_to_try = [MODEL]
        if MODEL != "gemini-3.5-flash-lite":
            models_to_try.append("gemini-3.5-flash-lite")
        for model_name in models_to_try:
            for attempt in range(2):
                try:
                    response = await generate_with_timeout(
                        client,
                        model_name,
                        request_contents,
                        types.GenerateContentConfig(temperature=0.1, max_output_tokens=300),
                    )
                    break
                except Exception as model_error:
                    last_error = model_error
                    status_code = getattr(model_error, "code", None)
                    is_server_error = type(model_error).__name__ == "ServerError" or status_code == 503
                    if not is_server_error:
                        raise
                    logging.warning("Gemini model %s temporarily unavailable (attempt %s): %s", model_name, attempt + 1, model_error)
                    if attempt == 0:
                        await asyncio.sleep(2)
            if response is not None:
                break
        if response is None:
            raise last_error or RuntimeError("Gemini models unavailable")
        answer = (response.text or "").strip()

        # Reject cut-off or malformed model output instead of sending a broken signal.
        valid_signal = any(word in answer.upper() for word in ("CALL", "PUT", "WAIT", "ՎԵՐԵՎ", "ՆԵՐՔԵՎ", "ՍՊԱՍԵԼ"))
        if len(answer) < 45 or not valid_signal:
            logging.warning("Gemini returned incomplete analysis; requesting a concise retry.")
            retry_contents = [
                "Նորից նայիր նույն screenshot-ը։ Պատասխանիր ամբողջական, շատ կարճ հայերենով՝ "
                "ՈՒՂՂՈՒԹՅՈՒՆ՝ ՎԵՐԵՎ/ՆԵՐՔԵՎ/ՍՊԱՍԵԼ; ԺԱՄԿԵՏ՝ M1/M3/անհայտ; "
                "ՊԱՏՃԱՌ՝ մեկ կարճ նախադասություն; ՎՍՏԱՀՈՒԹՅՈՒՆ՝ ցածր/միջին/բարձր։ "
                "Եթե վստահ չես՝ WAIT։ Մի կտրիր պատասխանը։",
                image_part,
            ]
            retry_response = await generate_with_timeout(
                client,
                MODEL,
                retry_contents,
                types.GenerateContentConfig(temperature=0.1, max_output_tokens=180),
            )
            retry_answer = (retry_response.text or "").strip()
            if len(retry_answer) >= 30 and any(word in retry_answer.upper() for word in ("CALL", "PUT", "WAIT", "ՎԵՐԵՎ", "ՆԵՐՔԵՎ", "ՍՊԱՍԵԼ")):
                answer = retry_answer
            else:
                answer = (
                    "ՈՒՂՂՈՒԹՅՈՒՆ՝ WAIT\n"
                    "ԺԱՄԿԵՏ՝ անհայտ\n"
                    "ՊԱՏՃԱՌ՝ AI-ն չվերադարձավ ամբողջական վերլուծություն։\n"
                    "ՎՍՏԱՀՈՒԹՅՈՒՆ՝ ցածր"
                )

        # Translate any legacy English direction labels before sending to Telegram.
        answer = answer.replace("CALL", "ՎԵՐԵՎ").replace("PUT", "ՆԵՐՔԵՎ").replace("WAIT", "ՍՊԱՍԵԼ")
        await message.reply_text(
            "📊 POCKET OPTION — ԱՐՀԵՍՏԱԿԱՆ ԲԱՆԱԿԱՆՈՒԹՅԱՆ ՎԵՐԼՈՒԾՈՒԹՅՈՒՆ\n\n"
            + answer
            + "\n\n⚠️ Սա screenshot-ի հիման վրա գնահատում է, ոչ երաշխավորված ազդանշան։ "
              "Սկզբում փորձարկիր demo հաշվով։"
        )
    except Exception as exc:
        logging.exception("Gemini chart image analysis failed")
        error_text = str(exc).lower()
        if isinstance(exc, asyncio.TimeoutError):
            diagnostic = "Gemini-ը 35 վայրկյանում չպատասխանեց։ Փորձիր նորից կամ ուղարկիր ավելի հստակ screenshot։"
        elif "quota" in error_text or "resource_exhausted" in error_text or "429" in error_text:
            diagnostic = "Gemini-ի անվճար հարցումների սահմանաչափը ժամանակավորապես սպառվել է։ Փորձիր ավելի ուշ։"
        elif "api key" in error_text or "unauthenticated" in error_text or "403" in error_text or "401" in error_text:
            diagnostic = "Gemini API բանալին սխալ է կամ հասանելիություն չունի։ Ստուգիր GEMINI_API_KEY Secret-ը։"
        else:
            diagnostic = f"Gemini-ի տեխնիկական սխալ՝ {type(exc).__name__}։"
        await update.message.reply_text("❌ " + diagnostic)
