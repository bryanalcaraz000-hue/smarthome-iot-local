import os
import tempfile
from dotenv import load_dotenv
from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, ContextTypes, MessageHandler, filters
from database import log_error
from ollama_agent import procesar_mensaje_asistente
from voice_engine import sintetizar_voz, transcribir_audio

load_dotenv()
TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")


async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "SmartHome IoT conectado.\n"
        "Puedes escribirme o enviarme una nota de voz para consultar temperatura, puerta, conteo o controlar las luces."
    )


async def manejar_texto(update: Update, context: ContextTypes.DEFAULT_TYPE):
    texto_usuario = update.message.text.strip()
    resultado = procesar_mensaje_asistente(texto_usuario, canal="telegram")
    respuesta = f"{resultado['respuesta']}\n\n⏱ {resultado['latencia_ms']} ms"
    await update.message.reply_text(respuesta)


async def manejar_voz(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.chat.send_action("record_voice")
    ogg_path = None
    out_audio = None

    try:
        voice_file = await update.message.voice.get_file()
        fd_in, ogg_path = tempfile.mkstemp(suffix=".ogg")
        os.close(fd_in)
        await voice_file.download_to_drive(ogg_path)

        texto_transcrito = transcribir_audio(ogg_path)
        resultado = procesar_mensaje_asistente(texto_transcrito, canal="telegram_voz")

        fd_out, out_audio = tempfile.mkstemp(suffix=".mp3")
        os.close(fd_out)
        sintetizar_voz(resultado["respuesta"], out_audio)

        await update.message.reply_text(
            f"🎙 Dijiste: \"{texto_transcrito}\"\n"
            f"🤖 {resultado['respuesta']}\n"
            f"⏱ {resultado['latencia_ms']} ms"
        )
        with open(out_audio, "rb") as audio_fp:
            await update.message.reply_voice(voice=audio_fp)

    except Exception as exc:
        log_error("TELEGRAM_VOZ", str(exc))
        await update.message.reply_text(f"Error procesando nota de voz: {exc}")
    finally:
        for path in (ogg_path, out_audio):
            if path and os.path.exists(path):
                os.remove(path)


def main():
    if not TOKEN:
        raise RuntimeError("Falta TELEGRAM_BOT_TOKEN en el archivo .env")
    app = ApplicationBuilder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, manejar_texto))
    app.add_handler(MessageHandler(filters.VOICE, manejar_voz))
    print("[TELEGRAM] Bot SmartHome escuchando mensajes y notas de voz...")
    app.run_polling()


if __name__ == "__main__":
    main()