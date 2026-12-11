import asyncio
import concurrent.futures
import os
import tempfile
import wave
import edge_tts
import numpy as np
import speech_recognition as sr
from faster_whisper import WhisperModel
from faster_whisper.audio import decode_audio

VOICE_NAME = os.getenv("TTS_VOICE_NAME", "es-MX-JorgeNeural")
_whisper_model: WhisperModel | None = None


def _ogg_a_wav_16k(input_path: str) -> str:
    """Decodifica .ogg/.mp3 a WAV mono 16kHz usando PyAV (incluido en faster-whisper)."""
    fd, wav_path = tempfile.mkstemp(suffix=".wav")
    os.close(fd)
    audio_float = decode_audio(input_path, sampling_rate=16000)
    audio_int16 = np.clip(audio_float * 32767, -32768, 32767).astype(np.int16)
    with wave.open(wav_path, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(16000)
        wf.writeframes(audio_int16.tobytes())
    return wav_path


def transcribir_audio(audio_path: str) -> str:
    global _whisper_model
    wav_path = _ogg_a_wav_16k(audio_path)
    try:
        if _whisper_model is None:
            _whisper_model = WhisperModel("base", device="cpu", compute_type="int8")
        segments, _ = _whisper_model.transcribe(wav_path, language="es", beam_size=1)
        texto = " ".join(seg.text.strip() for seg in segments).strip()
        if texto:
            return texto

        recognizer = sr.Recognizer()
        with sr.AudioFile(wav_path) as source:
            audio_data = recognizer.record(source)
        return str(recognizer.recognize_google(audio_data, language="es-MX"))
    finally:
        if os.path.exists(wav_path):
            os.remove(wav_path)


def sintetizar_voz(texto: str, salida_path: str) -> str:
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