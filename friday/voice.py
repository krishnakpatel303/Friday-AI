import asyncio
import os
import re
import tempfile
import threading
import edge_tts
import speech_recognition as sr

try:
    import pygame
except Exception:
    pygame = None

VOICE_EN = "en-IN-NeerjaNeural"
VOICE_HI = "hi-IN-SwaraNeural"

_AUDIO_LOCK = threading.Lock()
_PLAY_GEN = 0
_MIXER_READY = False


def _ensure_mixer():
    global _MIXER_READY
    if pygame is None:
        return False
    if not _MIXER_READY:
        pygame.mixer.init()
        _MIXER_READY = True
    return True


def stop_speaking():
    """Interrupt any currently playing TTS audio."""
    global _PLAY_GEN
    with _AUDIO_LOCK:
        _PLAY_GEN += 1
        if _ensure_mixer():
            try:
                pygame.mixer.music.stop()
            except Exception:
                pass


def pick_voice(text: str) -> str:
    return VOICE_HI if re.search(r"[\u0900-\u097F]", text) else VOICE_EN


async def _synthesize_mp3(text: str, out_path: str, voice: str):
    communicate = edge_tts.Communicate(text=text, voice=voice)
    await communicate.save(out_path)


def speak_text(text: str):
    """Synthesize and play FRIDAY's reply; safely replaceable if interrupted."""
    global _PLAY_GEN
    if not text.strip():
        return
    with _AUDIO_LOCK:
        _PLAY_GEN += 1
        gen = _PLAY_GEN

    voice = pick_voice(text)
    with tempfile.NamedTemporaryFile(delete=False, suffix=".mp3") as tmp:
        mp3_path = tmp.name

    try:
        asyncio.run(_synthesize_mp3(text, mp3_path, voice=voice))
        if gen != _PLAY_GEN:
            return
        if _ensure_mixer():
            pygame.mixer.music.load(mp3_path)
            pygame.mixer.music.play()
            while pygame.mixer.music.get_busy():
                if gen != _PLAY_GEN:
                    pygame.mixer.music.stop()
                    break
                pygame.time.Clock().tick(20)
    finally:
        try:
            if _ensure_mixer():
                pygame.mixer.music.unload()
        except Exception:
            pass
        if os.path.exists(mp3_path):
            try:
                os.remove(mp3_path)
            except OSError:
                pass


def listen_once(lang_pref: str = "hinglish", timeout: float = 5.0, phrase_time_limit: float = 8.0) -> str:
    """Capture English, Hindi, or Hinglish speech with fallback recognition."""
    primary = "en-IN" if lang_pref == "en-IN" else "hi-IN"
    fallback = "hi-IN" if primary == "en-IN" else "en-IN"

    recognizer = sr.Recognizer()
    with sr.Microphone() as source:
        recognizer.adjust_for_ambient_noise(source, duration=0.35)
        audio = recognizer.listen(source, timeout=timeout, phrase_time_limit=phrase_time_limit)

    try:
        return recognizer.recognize_google(audio, language=primary)
    except Exception:
        return recognizer.recognize_google(audio, language=fallback)
