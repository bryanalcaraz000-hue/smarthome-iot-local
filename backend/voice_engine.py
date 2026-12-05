import asyncio
import concurrent.futures
import os
import subprocess
import tempfile
import edge_tts
import speech_recognition as sr
from faster_whisper import WhisperModel

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SAMPLE_WAV = os.path.join(BASE_DIR, "docs", "voz_integrante.wav")

# Voz neuronal en español de México (puedes cambiarla a es-MX-DaliaNeural si prefieres voz femenina)
VOICE_NAME = os.getenv("TTS_VOICE_NAME", "es-MX-JorgeNeural")

_whisper_model: WhisperModel | None = None


def _convertir_a_wav_16k(input_path: str) -> str:
    """Convierte notas de voz (.ogg/.mp3) a WAV mono 16kHz si ffmpeg está instalado."""
    fd, wav_path = tempfile.mkstemp(suffix=".wav")
    os.close(fd)
    try:
        subprocess.run(
            ["ffmpeg", "-y", "-i", input_path, "-ar", "16000", "-ac", "1", wav_path],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=True,
        )
        return wav_path
    except Exception:
        if os.path.exists(wav_path):
            os.remove(wav_path)
        return input_path


def transcribir_audio(audio_path: str) -> str:
    """Transcribe un archivo de audio a texto en español."""
    global _whisper_model
    wav_path = _convertir_a_wav_16k(audio_path)

    try:
        if _whisper_model is None:
            _whisper_model = WhisperModel("base", device="cpu", compute_type="int8")
        segments, _ = _whisper_model.transcribe(wav_path, language="es", beam_size=1)
        texto = " ".join(seg.text.strip() for seg in segments).strip()
        if texto:
            return texto
    except Exception:
        pass

    # Respaldo con SpeechRecognition
    recognizer = sr.Recognizer()
    with sr.AudioFile(wav_path) as source:
        audio_data = recognizer.record(source)
    return str(recognizer.recognize_google(audio_data, language="es-MX"))


def sintetizar_voz(texto: str, salida_path: str) -> str:
    """Genera la respuesta en audio (.mp3) en español sin bloquear Telegram."""
    async def _generar():
        communicate = edge_tts.Communicate(texto, voice=VOICE_NAME)
        await communicate.save(salida_path)

    try:
        asyncio.get_running_loop()
        with concurrent.futures.ThreadPoolExecutor(max_workers=1) as executor:
            executor.submit(asyncio.run, _generar()).result()
    except RuntimeError:
        asyncio.run(_generar())

    return salida_path