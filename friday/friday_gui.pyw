import asyncio
import ctypes
from ctypes import wintypes
import difflib
import hashlib
import io
import json
import math
import os
import random
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import threading
import time
import tkinter as tk
from datetime import datetime
import urllib.parse
import webbrowser
import wave

import customtkinter as ctk
import edge_tts
import pygame
import speech_recognition as sr
from dotenv import load_dotenv
from google import genai
from google.genai import types

try:
    import yt_dlp
except ImportError:
    yt_dlp = None

try:
    import pystray
    from PIL import Image, ImageDraw, ImageGrab
except ImportError:
    pystray = None
    Image = None
    ImageDraw = None
    ImageGrab = None

try:
    import numpy as np
except ImportError:
    np = None

try:
    import pyaudiowpatch as pyaudio
except ImportError:
    pyaudio = None

try:
    from comtypes import CLSCTX_ALL, CoInitialize, cast, POINTER
    from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume
except Exception:
    AudioUtilities = None
    IAudioEndpointVolume = None
    CLSCTX_ALL = None
    CoInitialize = None
    cast = None
    POINTER = None

try:
    import screen_brightness_control as sbc
except ImportError:
    sbc = None

try:
    import psutil
except ImportError:
    psutil = None

if getattr(sys, "frozen", False):
    BASE_DIR = os.path.dirname(sys.executable)
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))

ENV_PATH = os.path.join(BASE_DIR, ".env")
PREFS_PATH = os.path.join(BASE_DIR, "friday_prefs.json")
LEXICON_PATH = os.path.join(BASE_DIR, "friday_lexicon.json")
MEMORY_PATH = os.path.join(BASE_DIR, "friday_memory.json")
MISTAKES_PATH = os.path.join(BASE_DIR, "friday_mistakes.json")
STT_TRAIN_PATH = os.path.join(BASE_DIR, "friday_stt_train.json")
DEBUG_LOG_PATH = os.path.join(BASE_DIR, "friday_debug.log")
ICO_PATH = os.path.join(BASE_DIR, "friday_icon.ico")

load_dotenv(ENV_PATH, override=True)
API_KEY = (os.getenv("GEMINI_API_KEY") or "").strip()
MODEL_ID = (os.getenv("GEMINI_MODEL") or "gemini-3.5-flash-lite").strip()

DEFAULT_HI_VOICE = "hi-IN-SwaraNeural"
DEFAULT_EN_VOICE = "en-IN-NeerjaNeural"

CREATOR_ANSWER = (
    "My creator is Krishna, full name Krishna Kumar Patel. "
    "He is studying in Sunbeam School, Ayodhya, Class 11, "
    "and lives in Ayodhya, Uttar Pradesh, India."
)
CREATOR_QUERY_RE = re.compile(
    r"\b(who\s+(is|was|are)\s+(your|ur)\s+(creator|maker|developer|author|owner|builder)"
    r"|who\s+(created|made|built|developed|coded)\s+(you|u|friday)"
    r"|tumhe\s+kisne\s+(banaya|bnaya|created)|tera\s+(creator|malik|banane\s+wala)\s+kaun)\b",
    re.IGNORECASE,
)

SHORTCUTS_GUIDE = [
    ("Voice & Hotkeys", [
        "Hey Friday  ->  Instant listen (always ON)",
        "Ctrl + M  ->  Listen now",
        "Ctrl + Alt + Space  ->  Hide / Show FRIDAY",
        "Ctrl + K  ->  Command Palette",
        "Esc  ->  Stop audio / listening",
        "F1  ->  Shortcuts guide",
    ]),
    ("System Controls", [
        "set volume to 65 / up to 100  ->  Exact target level",
        "set brightness to 50 / up to 100  ->  Exact target level",
        "open settings / task manager / control panel / services",
        "open <app>  ->  Scored Windows Start Menu match",
        "open <site>  ->  Any website or domain",
    ]),
    ("Media & Screen", [
        "play <song or artist>  ->  Opens YouTube + reactive HUD EQ",
        "read screen / look at my screen  ->  Captures desktop & open windows",
        "fix that: <rule>  ->  Saves mistake lesson",
    ]),
]

SYSTEM_SETTINGS_TARGETS = {
    "settings": "ms-settings:",
    "windows settings": "ms-settings:",
    "display settings": "ms-settings:display",
    "sound settings": "ms-settings:sound",
    "bluetooth": "ms-settings:bluetooth",
    "wifi": "ms-settings:network-wifi",
    "wi-fi": "ms-settings:network-wifi",
    "control panel": "control.exe",
    "task manager": "taskmgr.exe",
    "device manager": "devmgmt.msc",
    "services": "services.msc",
    "registry editor": "regedit.exe",
}

APP_ALIASES = {
    "vs code": ["Code.exe", "code.cmd"],
    "visual studio code": ["Code.exe", "code.cmd"],
    "code": ["Code.exe", "code.cmd"],
    "chrome": ["chrome.exe"],
    "google chrome": ["chrome.exe"],
    "spotify": ["Spotify.exe", "spotify:"],
    "discord": ["Discord.exe"],
    "notepad": ["notepad.exe"],
    "calculator": ["calc.exe"],
    "calc": ["calc.exe"],
    "file explorer": ["explorer.exe"],
    "explorer": ["explorer.exe"],
    "terminal": ["wt.exe", "cmd.exe"],
    "cmd": ["cmd.exe"],
    "paint": ["mspaint.exe"],
}

COMMON_EXE_PATHS = {
    "chrome.exe": [
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        os.path.expandvars(r"%LocalAppData%\Google\Chrome\Application\chrome.exe"),
    ],
    "Code.exe": [
        os.path.expandvars(r"%LocalAppData%\Programs\Microsoft VS Code\Code.exe"),
        r"C:\Program Files\Microsoft VS Code\Code.exe",
    ],
}

SITE_SHORTCUTS = {
    "youtube": "https://www.youtube.com",
    "yt": "https://www.youtube.com",
    "google": "https://www.google.com",
    "github": "https://github.com",
    "gmail": "https://mail.google.com",
    "chatgpt": "https://chatgpt.com",
    "reddit": "https://www.reddit.com",
    "netflix": "https://www.netflix.com",
    "x": "https://x.com",
    "wikipedia": "https://en.wikipedia.org",
}

NUMBER_WORDS = {
    "zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
    "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
    "twenty": 20, "thirty": 30, "forty": 40, "fifty": 50,
    "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90, "hundred": 100,
}

HUD_PRESETS = {
    "Aether": {
        "bg": "#050913", "panel": "#0B1324", "panel_alt": "#121E36", "grid": "#172642",
        "line": "#2D5B99", "cyan": "#38BDF8", "teal": "#2DD4BF", "coral": "#FB7185",
        "peach": "#FBBF24", "pink": "#A78BFA", "text": "#F1F5F9", "muted": "#8AA2C4",
        "user_bg": "#152E54", "ai_bg": "#0E1C33",
    },
    "Obsidian": {
        "bg": "#07090D", "panel": "#0F141C", "panel_alt": "#171F2B", "grid": "#1D2636",
        "line": "#384B66", "cyan": "#7DD3FC", "teal": "#5EEAD4", "coral": "#FDA4AF",
        "peach": "#FDE68A", "pink": "#DDD6FE", "text": "#F8FAFC", "muted": "#94A3B8",
        "user_bg": "#1B293D", "ai_bg": "#121924",
    },
    "Solar": {
        "bg": "#110B07", "panel": "#1C130D", "panel_alt": "#2A1D14", "grid": "#362519",
        "line": "#8A5630", "cyan": "#FBBF24", "teal": "#34D399", "coral": "#FB7185",
        "peach": "#FB923C", "pink": "#F472B6", "text": "#FFFDF7", "muted": "#D1AE88",
        "user_bg": "#302015", "ai_bg": "#21160F",
    },
    "Violet": {
        "bg": "#090618", "panel": "#130D2E", "panel_alt": "#1D1542", "grid": "#261C54",
        "line": "#6549C2", "cyan": "#67E8F9", "teal": "#A78BFA", "coral": "#FB7185",
        "peach": "#FDE047", "pink": "#F472B6", "text": "#F7F5FF", "muted": "#A99ED9",
        "user_bg": "#251B54", "ai_bg": "#171136",
    },
}

STAGE_HEIGHTS = {"Compact": 296, "Balanced": 388, "Expanded": 456}

FONT_STYLES = {
    "Modern Clean": "Segoe UI",
    "Geometric": "Bahnschrift",
    "Editorial": "Georgia",
    "Tech Mono": "Consolas",
}

MENU_META = [
    ("Customize HUD", "Theme, stage size, fonts & layers", "_open_customize_modal"),
    ("Shortcuts (F1)", "Hotkeys & voice commands", "_open_shortcuts_modal"),
    ("Command Palette (Ctrl+K)", "Quick actions & controls", "_open_command_palette"),
    ("Always on Top", "Pin FRIDAY above windows", "_toggle_topmost"),
    ("Run on Startup", "Launch with Windows", "_toggle_startup"),
    ("Clear Chat", "Reset messages & points", "_clear_chat"),
    ("Minimize to Tray", "Hide to system tray", "_minimize_to_tray"),
]

DEFAULT_LEXICON = {
    "autocorrect": {
        "yuotube": "youtube", "yutube": "youtube", "gogle": "google",
        "vscod": "vs code", "chorme": "chrome", "pyhton": "python",
        "brighness": "brightness", "volum": "volume",
    },
    "pronunciation": {r"\bAPI\b": "API", r"\bUI\b": "UI", r"\bSQL\b": "SQL", r"\bJSON\b": "JSON"},
}
DEFAULT_MEMORY = {"facts": [], "tasks": [], "history": []}
DEFAULT_MISTAKES = {"rules": [], "stt_fixes": {}, "retries": []}
DEFAULT_STT_TRAIN = {"aliases": {"hey awake": "hey friday", "hey a wake": "hey friday"}, "samples": []}
DEFAULT_PREFS = {
    "font_style": "Modern Clean",
    "hi_voice": DEFAULT_HI_VOICE,
    "en_voice": DEFAULT_EN_VOICE,
    "voice_rate": 0,
    "voice_enabled": True,
    "sound_fx_enabled": True,
    "always_on_top": False,
    "run_on_startup": False,
    "hud_preset": "Aether",
    "stage_height": "Balanced",
    "show_rings": True,
    "show_wave": True,
    "show_telemetry": True,
    "bubble_font_size": 15,
    "bubble_max_width": 680,
    "show_timestamps": True,
    "window_pos": None,
    "window_size": [1220, 920],
}

SYSTEM_INSTRUCTION = """You are FRIDAY, a sharp, fast personal AI assistant on Windows.
Never output LaTeX delimiters (no $, no \\text{}, no \\frac). Use plain readable text like KE = 1/2 m v^2, u = 20 m/s, H ≈ 20.4 m.
LANGUAGE RULES:
- Hinglish/Hindi -> LANG: hi, SPOKEN in natural Roman Hinglish.
- English -> LANG: en, SPOKEN in natural English.
- CHAT_EN: clean English.
- POINTS: 3-4 short items separated by ' | '.
- Do NOT mention your creator unless asked.
Always reply in 4 lines:
LANG: en
SPOKEN: <text>
CHAT_EN: <text>
POINTS: <p1 | p2 | p3>"""

EXPLICIT_MUSIC_RE = re.compile(
    r"^\s*(?:please\s+)?(?:play|put on|stream)\s+(.+)$|^\s*(?:gaana|gana)\s+(?:chalao|chala|bajao|baja|lagao)\s*(.*)$",
    re.IGNORECASE,
)
OPEN_CMD_RE = re.compile(r"^(?:open|launch|start|run|go to|visit)\s+(.+)$", re.IGNORECASE)

_SUPERSCRIPTS = str.maketrans("0123456789+-=()", "⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻⁼⁽⁾")
_RECENT_TRACKS: list[str] = []
_ICON_HANDLES: list[int] = []


def _clean_display_text(text: str) -> str:
    s = (text or "").strip()
    if not s:
        return ""
    s = re.sub(r"\\text\s*\{([^}]*)\}", r"\1", s)
    s = re.sub(r"\\mathrm\s*\{([^}]*)\}", r"\1", s)
    s = re.sub(r"\\frac\s*\{([^}]*)\}\s*\{([^}]*)\}", r"(\1/\2)", s)
    s = s.replace("\\approx", "≈").replace("\\times", "×").replace("\\cdot", "·")
    s = s.replace("$$", "").replace("$", "")
    s = re.sub(r"\*\*([^*]+)\*\*", r"\1", s)
    s = re.sub(r"\^\{([^}]+)\}", lambda m: m.group(1).translate(_SUPERSCRIPTS), s)
    s = re.sub(r"\^([0-9]+)", lambda m: m.group(1).translate(_SUPERSCRIPTS), s)
    s = re.sub(r"[ \t]+", " ", s)
    return s.strip()


def _log_debug(msg: str):
    try:
        with open(DEBUG_LOG_PATH, "a", encoding="utf-8") as f:
            f.write(f"[{datetime.now().strftime('%H:%M:%S')}] {msg}\n")
    except Exception:
        pass


def _set_windows_app_id(app_id: str = "Krishna.FRIDAY.HUD.15.App"):
    if os.name == "nt":
        try:
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(app_id)
        except Exception:
            pass


def _ensure_icon_ico() -> str | None:
    if Image is None or ImageDraw is None:
        return ICO_PATH if os.path.exists(ICO_PATH) else None
    img = Image.new("RGBA", (256, 256), (5, 9, 19, 255))
    d = ImageDraw.Draw(img)
    d.ellipse((16, 16, 240, 240), outline="#38BDF8", width=14)
    d.ellipse((52, 52, 204, 204), outline="#2DD4BF", width=6)
    d.ellipse((98, 98, 158, 158), fill="#FB7185")
    try:
        img.save(ICO_PATH, format="ICO", sizes=[(256, 256), (64, 64), (48, 48), (32, 32), (16, 16)])
        return ICO_PATH
    except Exception:
        return ICO_PATH if os.path.exists(ICO_PATH) else None


def _get_top_hwnd(window) -> int:
    user32 = ctypes.windll.user32
    hwnd = int(window.winfo_id())
    root = user32.GetAncestor(hwnd, 3)
    if root:
        hwnd = int(root)
    owner = user32.GetWindow(hwnd, 4)
    while owner:
        hwnd = int(owner)
        owner = user32.GetWindow(hwnd, 4)
    return hwnd


def _apply_window_taskbar_icon(window, ico_path: str | None = None):
    ico_path = ico_path or _ensure_icon_ico()
    if ico_path and os.path.exists(ico_path):
        try:
            window.iconbitmap(default=ico_path)
        except Exception:
            pass
    if os.name != "nt":
        return
    try:
        window.update_idletasks()
        user32 = ctypes.windll.user32
        hwnd = _get_top_hwnd(window)
        GWL_EXSTYLE, WS_EX_APPWINDOW, WS_EX_TOOLWINDOW = -20, 0x00040000, 0x00000080
        get_ex = user32.GetWindowLongPtrW if ctypes.sizeof(ctypes.c_void_p) == 8 else user32.GetWindowLongW
        set_ex = user32.SetWindowLongPtrW if ctypes.sizeof(ctypes.c_void_p) == 8 else user32.SetWindowLongW
        cur = int(get_ex(hwnd, GWL_EXSTYLE))
        new = (cur & ~WS_EX_TOOLWINDOW) | WS_EX_APPWINDOW
        if new != cur:
            set_ex(hwnd, GWL_EXSTYLE, new)
        hbig = int(user32.LoadImageW(None, ico_path, 1, 256, 256, 0x0010) or 0) if ico_path else 0
        hsm = int(user32.LoadImageW(None, ico_path, 1, 32, 32, 0x0010) or 0) if ico_path else 0
        for h in (hbig, hsm):
            if h:
                _ICON_HANDLES.append(h)
        set_cls = user32.SetClassLongPtrW if ctypes.sizeof(ctypes.c_void_p) == 8 else user32.SetClassLongW
        if hbig:
            user32.SendMessageW(hwnd, 0x0080, 1, hbig)
            set_cls(hwnd, -14, hbig)
        if hsm:
            user32.SendMessageW(hwnd, 0x0080, 0, hsm)
            set_cls(hwnd, -34, hsm)
    except Exception as exc:
        _log_debug(f"icon error: {exc}")


def _build_tone_wav_bytes(freq_hz: float, duration_s: float = 0.04, volume: float = 0.09) -> bytes:
    sr_hz = 22050
    n = int(sr_hz * duration_s)
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr_hz)
        out = bytearray()
        for i in range(n):
            env = math.sin(math.pi * (i / max(1, n))) ** 1.6
            val = int(32767 * volume * env * math.sin(2.0 * math.pi * freq_hz * (i / sr_hz)))
            out.extend(struct.pack("<h", val))
        wf.writeframes(out)
    return buf.getvalue()


def _load_json(path: str, default: dict) -> dict:
    data = json.loads(json.dumps(default))
    try:
        if os.path.exists(path):
            with open(path, "r", encoding="utf-8") as f:
                saved = json.load(f)
            if isinstance(saved, dict):
                for k, v in saved.items():
                    if k in data and isinstance(data[k], dict) and isinstance(v, dict):
                        data[k].update(v)
                    elif k in data:
                        data[k] = v
    except Exception:
        pass
    return data


def _save_json(path: str, data: dict):
    try:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
    except Exception:
        pass


def _list_open_windows() -> list[str]:
    if os.name != "nt":
        return []
    user32 = ctypes.windll.user32
    titles = []
    EnumWindowsProc = ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)

    def _cb(hwnd, _lparam):
        if user32.IsWindowVisible(hwnd):
            n = user32.GetWindowTextLengthW(hwnd)
            if n > 0:
                buf = ctypes.create_unicode_buffer(n + 1)
                user32.GetWindowTextW(hwnd, buf, n + 1)
                title = buf.value.strip()
                if title and title not in ("Program Manager", "FRIDAY"):
                    titles.append(title)
        return True

    user32.EnumWindows(EnumWindowsProc(_cb), 0)
    return titles[:15]


def _capture_desktop_screenshot(out_path: str, hide_window=None):
    if ImageGrab is None:
        raise RuntimeError("Pillow is not installed.")
    was_topmost = False
    if hide_window is not None:
        try:
            was_topmost = bool(hide_window.attributes("-topmost"))
            hide_window.attributes("-topmost", False)
            hide_window.iconify()
            hide_window.update()
            time.sleep(0.35)
        except Exception:
            pass
    try:
        try:
            img = ImageGrab.grab(all_screens=True)
        except TypeError:
            img = ImageGrab.grab()
        img.save(out_path)
    finally:
        if hide_window is not None:
            try:
                hide_window.deiconify()
                hide_window.attributes("-topmost", was_topmost)
                _apply_window_taskbar_icon(hide_window)
            except Exception:
                pass


def _normalize_voice_command(text: str, stt_fixes: dict | None = None, stt_aliases: dict | None = None) -> str:
    s = (text or "").strip()
    for mapping in (stt_aliases or {}, stt_fixes or {}):
        for wrong, right in mapping.items():
            s = re.sub(rf"\b{re.escape(wrong)}\b", right, s, flags=re.IGNORECASE)
    for pat, rep in [
        (r"\b(hey\s+awake|hey\s+a\s+wake|ok\s+awake)\b", "hey friday"),
        (r"\bvolume\s+(kam|ghatao|neeche|down)\b", "volume down"),
        (r"\bvolume\s+(badhao|zyada|upar|up)\b", "volume up"),
        (r"\bawaaz\s+band\b", "mute"),
        (r"\b(screen\s+pe\s+kya\s+hai|ye\s+kya\s+hai|monitor\s+screen)\b", "look at my screen"),
        (r"\b(visual\s+studio\s+code|vs\s*code)\b", "vs code"),
    ]:
        s = re.sub(pat, rep, s, flags=re.IGNORECASE)
    return s


def _words_to_number(fragment: str) -> int | None:
    tokens = re.findall(r"[a-z]+|\d+", fragment.lower())
    if not tokens:
        return None
    current = 0
    matched = False
    for tok in tokens:
        if tok.isdigit():
            return max(0, min(100, int(tok)))
        if tok in NUMBER_WORDS:
            matched = True
            val = NUMBER_WORDS[tok]
            current = (current or 1) * 100 if val == 100 else current + val
    return max(0, min(100, current)) if matched else None


def _parse_target_level(text: str, kind: str) -> int | None:
    low = (text or "").lower()
    if kind not in low:
        return None
    for pat in (
        rf"\b{kind}\b.*?(?:up\s+to|to|at)?\s*(\d{{1,3}})\s*%?",
        rf"(?:up\s+to|to|at)\s*(\d{{1,3}})\s*%?.*?\b{kind}\b",
    ):
        m = re.search(pat, low)
        if m:
            return max(0, min(100, int(m.group(1))))
    mw = re.search(rf"\b{kind}\b.*?(?:up\s+to|to|at)?\s+([a-z]+(?:\s+[a-z]+)?)", low)
    return _words_to_number(mw.group(1)) if mw else None


def _get_endpoint_volume():
    if os.name != "nt" or AudioUtilities is None or IAudioEndpointVolume is None:
        return None
    try:
        if CoInitialize is not None:
            try:
                CoInitialize()
            except Exception:
                pass
        speakers = AudioUtilities.GetSpeakers()
        if hasattr(speakers, "EndpointVolume") and speakers.EndpointVolume is not None:
            return speakers.EndpointVolume
        raw_dev = getattr(speakers, "_dev", None) or getattr(speakers, "device", None) or speakers
        iface = raw_dev.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
        return cast(iface, POINTER(IAudioEndpointVolume))
    except Exception as exc:
        _log_debug(f"pycaw activate failed: {exc}")
        return None


def _get_volume_percent() -> int | None:
    vol = _get_endpoint_volume()
    if vol is None:
        return None
    try:
        return round(float(vol.GetMasterVolumeLevelScalar()) * 100.0)
    except Exception:
        return None


def _set_volume_percent(level=None, delta=None, mute=None) -> str:
    vol = _get_endpoint_volume()
    if vol is not None:
        try:
            if mute is not None:
                vol.SetMute(1 if mute else 0, None)
                return "Muted audio." if mute else "Unmuted audio."
            cur = float(vol.GetMasterVolumeLevelScalar()) * 100.0
            target = max(0, min(100, int(level if level is not None else round(cur + (delta or 0)))))
            vol.SetMasterVolumeLevelScalar(target / 100.0, None)
            vol.SetMute(0, None)
            actual = round(float(vol.GetMasterVolumeLevelScalar()) * 100.0)
            return f"Volume set to {actual}%."
        except Exception as exc:
            _log_debug(f"volume error: {exc}")
    if mute is True:
        ctypes.windll.user32.keybd_event(0xAD, 0, 0, 0)
        ctypes.windll.user32.keybd_event(0xAD, 0, 2, 0)
        return "Toggled mute."
    vk = 0xAF if (delta or 0) >= 0 else 0xAE
    steps = max(1, abs(int(delta or 10)) // 2) if level is None else 50
    if level == 0:
        vk, steps = 0xAE, 50
    for _ in range(steps):
        ctypes.windll.user32.keybd_event(vk, 0, 0, 0)
        ctypes.windll.user32.keybd_event(vk, 0, 2, 0)
    return f"Volume adjusted toward {level}%." if level is not None else ("Increased volume." if (delta or 0) >= 0 else "Decreased volume.")


def _get_brightness_percent() -> int | None:
    if sbc is not None:
        try:
            cur = sbc.get_brightness()
            val = cur[0] if isinstance(cur, list) and cur else cur
            return int(val) if val is not None else None
        except Exception:
            pass
    return None


def _set_brightness(level=None, delta=None) -> str:
    if sbc is not None:
        try:
            cur_list = sbc.get_brightness()
            cur_v = cur_list[0] if isinstance(cur_list, list) and cur_list else (cur_list or 50)
            target = max(0, min(100, int(level if level is not None else int(cur_v) + (delta or 0))))
            sbc.set_brightness(target)
            return f"Brightness set to {target}%."
        except Exception as exc:
            _log_debug(f"sbc error: {exc}")
    if os.name == "nt":
        try:
            target = max(0, min(100, int(level if level is not None else 50 + (delta or 0))))
            ps = f"(Get-CimInstance -Namespace root/wmi -ClassName WmiMonitorBrightnessMethods).WmiSetBrightness(1,{target})"
            subprocess.run(["powershell", "-NoProfile", "-Command", ps], check=True, timeout=5)
            return f"Brightness set to {target}%."
        except Exception as exc:
            _log_debug(f"wmi brightness error: {exc}")
    return f"Brightness control unavailable on this monitor (requested {level if level is not None else delta})."


def _open_url_in_chrome(url: str) -> bool:
    for p in COMMON_EXE_PATHS["chrome.exe"]:
        if os.path.exists(p):
            try:
                subprocess.Popen([p, url], shell=False, creationflags=subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP)
                return True
            except Exception:
                continue
    if os.name == "nt":
        try:
            os.startfile(url)
            return True
        except Exception:
            pass
    try:
        return bool(webbrowser.open(url, new=2))
    except Exception:
        return False


def open_website(url_or_site: str) -> str:
    cleaned = re.sub(r"^(?:open|go\s+to|launch|visit)\s+", "", (url_or_site or "").strip().lower()).strip()
    cleaned = cleaned.replace(" dot ", ".").replace(" slash ", "/")
    if cleaned in SITE_SHORTCUTS:
        url = SITE_SHORTCUTS[cleaned]
    elif cleaned.startswith(("http://", "https://")):
        url = cleaned
    elif cleaned.startswith("www.") or re.search(r"\.[a-z]{2,}(?:/|$)", cleaned):
        url = f"https://{cleaned}"
    elif " " not in cleaned and cleaned:
        url = f"https://{cleaned}.com"
    else:
        url = f"https://www.google.com/search?q={urllib.parse.quote(cleaned)}"
    return f"Opened {url}." if _open_url_in_chrome(url) else f"Unable to open {url}."


def open_application(query: str) -> str:
    cleaned = re.sub(r"\b(open|launch|start|run|kholo|please|app|application)\b", "", (query or "").lower()).strip()
    if not cleaned:
        return "Please specify an app name."
    if cleaned in SYSTEM_SETTINGS_TARGETS:
        try:
            os.startfile(SYSTEM_SETTINGS_TARGETS[cleaned])
            return f"Opened {cleaned}."
        except Exception as exc:
            return f"Unable to open {cleaned}: {exc}"
    for alias, targets in APP_ALIASES.items():
        if cleaned == alias:
            for t in targets:
                if t.endswith(":"):
                    try:
                        os.startfile(t)
                        return f"Opened {alias}."
                    except Exception:
                        pass
                for p in COMMON_EXE_PATHS.get(t, []):
                    if os.path.exists(p):
                        subprocess.Popen([p], shell=False, creationflags=subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP)
                        return f"Opened {alias}."
                w = shutil.which(t)
                if w:
                    subprocess.Popen([w], shell=False, creationflags=subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP)
                    return f"Opened {alias}."
    w = shutil.which(cleaned)
    if w:
        subprocess.Popen([w], shell=False, creationflags=subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP)
        return f"Opened {cleaned}."
    apps = {}
    for root in (
        os.path.expandvars(r"%ProgramData%\Microsoft\Windows\Start Menu\Programs"),
        os.path.expandvars(r"%AppData%\Microsoft\Windows\Start Menu\Programs"),
    ):
        if not os.path.isdir(root):
            continue
        for dirpath, _, filenames in os.walk(root):
            for fn in filenames:
                if fn.lower().endswith(".lnk"):
                    apps.setdefault(re.sub(r"\s+", " ", os.path.splitext(fn)[0]).strip().lower(), os.path.join(dirpath, fn))
    if apps:
        scored = sorted(
            (
                difflib.SequenceMatcher(None, cleaned, name).ratio() + (0.35 if f" {cleaned}" in f" {name}" else 0.0),
                name,
                path,
            )
            for name, path in apps.items()
        )
        best_score, best_name, best_path = scored[-1]
        if best_score >= 0.62:
            try:
                os.startfile(best_path)
                return f"Opened {best_name}."
            except Exception:
                pass
    return open_website(cleaned)


def search_on_website(query: str, site: str = "google") -> str:
    templates = {
        "youtube": "https://www.youtube.com/results?search_query={q}",
        "google": "https://www.google.com/search?q={q}",
        "github": "https://github.com/search?q={q}",
    }
    url = templates.get((site or "google").lower(), templates["google"]).format(q=urllib.parse.quote(query.strip()))
    return f"Searched '{query}'." if _open_url_in_chrome(url) else "Search failed."


def play_music_with_meta(raw_song: str) -> tuple[str, str]:
    query = (raw_song or "").strip(" .,!?") or "music"
    if yt_dlp:
        try:
            with yt_dlp.YoutubeDL({"quiet": True, "no_warnings": True, "skip_download": True, "extract_flat": "in_playlist"}) as ydl:
                info = ydl.extract_info(f"ytsearch10:{query}", download=False)
                cands = [
                    (e.get("webpage_url") or f"https://www.youtube.com/watch?v={e['id']}", e.get("title") or query)
                    for e in (info.get("entries") or [] if isinstance(info, dict) else [])
                    if isinstance(e, dict) and e.get("id")
                ]
                if cands:
                    url, title = random.choice([c for c in cands if c[0] not in _RECENT_TRACKS] or cands)
                    _RECENT_TRACKS.append(url)
                    del _RECENT_TRACKS[:-20]
                    if _open_url_in_chrome(url):
                        return f"Playing '{title}' on YouTube.", title
        except Exception as exc:
            _log_debug(f"yt_dlp error: {exc}")
    url = f"https://www.youtube.com/results?search_query={urllib.parse.quote(query)}"
    return (f"Opened YouTube for '{query}'.", query) if _open_url_in_chrome(url) else ("Unable to open Chrome.", query)


def play_music(query: str, platform: str = "auto") -> str:
    return play_music_with_meta(query)[0]


def _parse_assistant_output(raw_text: str, query_text: str):
    lang, spoken, chat_en, points_raw = "en", "", "", ""
    for line in (raw_text or "").splitlines():
        u = line.upper().strip()
        if u.startswith("LANG:"):
            lang = "hi" if line.split(":", 1)[1].strip().lower().startswith("hi") else "en"
        elif u.startswith("SPOKEN:"):
            spoken = line.split(":", 1)[1].strip()
        elif u.startswith("CHAT_EN:"):
            chat_en = line.split(":", 1)[1].strip()
        elif u.startswith("POINTS:"):
            points_raw = line.split(":", 1)[1].strip()
    spoken = _clean_display_text(spoken or (raw_text or "").strip() or "Ready.")
    chat_en = _clean_display_text(chat_en or re.sub(r"[\u0900-\u097F]+", "", spoken).strip() or "Done.")
    points = [_clean_display_text(p.strip("•*- ")) for p in (points_raw.split("|") if points_raw else []) if p.strip("•*- ")]
    return lang, spoken, chat_en, (points or [_clean_display_text(query_text)])[:5]


def _estimate_audio_amp_series(sound: pygame.mixer.Sound, buckets: int = 48) -> list[float]:
    if np is not None:
        try:
            arr = np.frombuffer(sound.get_raw(), dtype=np.int16)
            if arr.size > 0:
                peak = max(float(np.max(arr)), 1.0)
                return [min(1.0, float(np.mean(c)) / (peak * 0.42)) for c in np.array_split(np.abs(arr).astype(np.float32), buckets)]
        except Exception:
            pass
    return [0.35 + 0.55 * abs(math.sin(i * 0.65)) for i in range(buckets)]


class LoopbackMeter:
    """Captures Windows WASAPI speaker loopback audio with safe 16-band FFT binning."""

    def __init__(self):
        self._lock = threading.Lock()
        self._bands = [0.0] * 16
        self._active = False
        self._stop = False
        self.pkg_installed = pyaudio is not None and np is not None
        self.status = "NO PKG" if not self.pkg_installed else "INIT"
        self.device_name = "NO PKG" if not self.pkg_installed else "SCANNING"
        if self.pkg_installed:
            threading.Thread(target=self._run, daemon=True).start()

    def _run(self):
        pa = stream = None
        try:
            pa = pyaudio.PyAudio()
            wasapi = pa.get_host_api_info_by_type(pyaudio.paWASAPI)
            default_out = pa.get_device_info_by_index(wasapi["defaultOutputDevice"])
            candidates = []
            if default_out.get("isLoopbackDevice"):
                candidates.append(default_out)
            if hasattr(pa, "get_loopback_device_info_generator"):
                all_lbs = list(pa.get_loopback_device_info_generator())
                for lb in all_lbs:
                    if default_out["name"][:18].lower() in lb.get("name", "").lower():
                        candidates.append(lb)
                for lb in all_lbs:
                    if lb not in candidates:
                        candidates.append(lb)
            for dev in candidates:
                try:
                    ch = max(1, int(dev.get("maxInputChannels", 2)))
                    rate = int(dev.get("defaultSampleRate", 48000))
                    stream = pa.open(
                        format=pyaudio.paInt16,
                        channels=ch,
                        rate=rate,
                        input=True,
                        input_device_index=dev["index"],
                        frames_per_buffer=1024,
                    )
                    self.device_name = dev.get("name", "WASAPI")[:22]
                    break
                except Exception:
                    stream = None
            if stream is None:
                raise RuntimeError("No WASAPI loopback device could be opened")
            self.status = "WASAPI"
            peak_env = 950.0
            while not self._stop:
                raw = stream.read(1024, exception_on_overflow=False)
                arr = np.frombuffer(raw, dtype=np.int16).astype(np.float32)
                if not arr.size:
                    continue
                mono = arr.reshape(-1, ch).mean(axis=1) if ch > 1 else arr
                rms = float(np.sqrt(np.mean(mono ** 2)))
                if rms < 28.0:
                    with self._lock:
                        self._bands = [b * 0.55 for b in self._bands]
                        self._active = max(self._bands) > 0.03
                    continue
                peak_env = max(rms, peak_env * 0.975)
                spec = np.abs(np.fft.rfft(mono * np.hanning(mono.size)))
                max_bin = max(18, min(spec.size - 1, int(mono.size * 12000 / max(8000, rate))))
                edges = np.linspace(1, max_bin, 17, dtype=int)
                norm = []
                for j in range(16):
                    a = int(edges[j])
                    b = max(a + 1, min(spec.size, int(edges[j + 1])))
                    energy = float(np.mean(spec[a:b])) / max(1.0, peak_env * 4.2)
                    tilt = 0.85 + (j / 15.0) * 0.45
                    norm.append(min(1.0, max(0.0, energy * tilt)))
                with self._lock:
                    self._bands = norm
                    self._active = True
        except Exception as exc:
            _log_debug(f"loopback error: {exc}")
            self.status = "LOOPBACK ERR"
            self.device_name = "ERR (see log)"
            with self._lock:
                self._active = False
        finally:
            try:
                if stream:
                    stream.stop_stream()
                    stream.close()
                if pa:
                    pa.terminate()
            except Exception:
                pass

    def snapshot(self) -> tuple[bool, list[float]]:
        with self._lock:
            return self._active, list(self._bands)

    def close(self):
        self._stop = True


ctk.set_appearance_mode("dark")


class FridayApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.prefs = _load_json(PREFS_PATH, DEFAULT_PREFS)
        self.lexicon = _load_json(LEXICON_PATH, DEFAULT_LEXICON)
        self.memory = _load_json(MEMORY_PATH, DEFAULT_MEMORY)
        self.mistakes = _load_json(MISTAKES_PATH, DEFAULT_MISTAKES)
        self.stt_train = _load_json(STT_TRAIN_PATH, DEFAULT_STT_TRAIN)
        for p, d in [(LEXICON_PATH, self.lexicon), (MEMORY_PATH, self.memory), (MISTAKES_PATH, self.mistakes), (STT_TRAIN_PATH, self.stt_train)]:
            if not os.path.exists(p):
                _save_json(p, d)

        self.hud_preset = self.prefs.get("hud_preset", "Aether")
        self.hud = HUD_PRESETS.get(self.hud_preset, HUD_PRESETS["Aether"])
        self.stage_height_key = self.prefs.get("stage_height", "Balanced")
        self.show_rings = bool(self.prefs.get("show_rings", True))
        self.show_wave = bool(self.prefs.get("show_wave", True))
        self.show_telemetry = bool(self.prefs.get("show_telemetry", True))

        self.font_style_name = self.prefs.get("font_style", "Modern Clean")
        self.font_family = FONT_STYLES.get(self.font_style_name, "Segoe UI")
        self.hi_voice = self.prefs.get("hi_voice", DEFAULT_HI_VOICE)
        self.en_voice = self.prefs.get("en_voice", DEFAULT_EN_VOICE)
        self.voice_rate = int(self.prefs.get("voice_rate", 0))
        self.voice_replies_enabled = bool(self.prefs.get("voice_enabled", True))
        self.sound_fx_enabled = bool(self.prefs.get("sound_fx_enabled", True))
        self.always_on_top = False
        self.run_on_startup = bool(self.prefs.get("run_on_startup", False))
        self.bubble_font_size = int(self.prefs.get("bubble_font_size", 15))
        self.bubble_max_width = int(self.prefs.get("bubble_max_width", 680))
        self.show_timestamps = bool(self.prefs.get("show_timestamps", True))

        self.title("FRIDAY")
        w, h = max(820, min(int(self.prefs.get("window_size", [1220, 920])[0]), 1800)), max(640, min(int(self.prefs.get("window_size", [1220, 920])[1]), 1200))
        pos = self.prefs.get("window_pos")
        self.geometry(f"{w}x{h}+{pos[0]}+{pos[1]}" if pos and len(pos) == 2 and -200 < pos[0] < 3200 else f"{w}x{h}")
        self.attributes("-topmost", False)

        self.client = genai.Client(api_key=API_KEY) if API_KEY else None
        self.chat = None
        self._init_error = ""
        if self.client:
            try:
                self.chat = self.client.chats.create(
                    model=MODEL_ID,
                    config=types.GenerateContentConfig(
                        system_instruction=self._build_system_instruction(),
                        tools=[play_music, open_application, open_website, search_on_website],
                        temperature=0.55,
                    ),
                )
            except Exception as exc:
                self._init_error = str(exc)
        else:
            self._init_error = f"GEMINI_API_KEY missing in {ENV_PATH}"

        self.recognizer = sr.Recognizer()
        self.recognizer.dynamic_energy_threshold = True
        self.recognizer.pause_threshold = 1.6
        self.recognizer.non_speaking_duration = 1.0

        self.voice_channel = None
        self._click_sound = None
        self._wake_sound = None
        self._tts_cache: dict[str, bytes] = {}
        try:
            pygame.mixer.init()
            pygame.mixer.set_num_channels(max(8, pygame.mixer.get_num_channels()))
            self.voice_channel = pygame.mixer.Channel(7)
            self._click_sound = pygame.mixer.Sound(io.BytesIO(_build_tone_wav_bytes(1120, 0.035, 0.07)))
            self._wake_sound = pygame.mixer.Sound(io.BytesIO(_build_tone_wav_bytes(1420, 0.08, 0.11)))
        except Exception:
            pass

        self.loopback = LoopbackMeter()
        self.is_busy = False
        self.mode = "IDLE"
        self._smooth_amp = 0.12
        self._mic_level = 0.0
        self._last_frame_ts = time.perf_counter()
        self._last_sys_ts = 0.0
        self._cpu_pct = 0
        self._ram_pct = 0
        self._closing = False
        self._turn_token = 0
        self._audio_series: list[float] = []
        self._audio_play_start = 0.0
        self._audio_duration = 1.0
        self._track_label = "IDLE EQ"
        self._tray_icon = None
        self._cancel_listen = threading.Event()
        self._menu_open = False
        self._menu_progress = 0.0
        self._menu_job = None
        self._vol_job = None
        self._bri_job = None
        self._welcome_start = time.perf_counter()
        self._history: list[str] = []
        self._history_idx = -1
        self._last_prompt = ""
        self._last_reply = ""
        self._timer_end = 0.0
        self._latency_ms = 0

        self._build_hud_layout()
        ico = _ensure_icon_ico()
        for delay in (0, 200, 900):
            self.after(delay, lambda p=ico: _apply_window_taskbar_icon(self, p))
        self._ensure_tray_icon(ico)

        self.bind_all("<F1>", lambda _e: (self._open_shortcuts_modal(), "break"))
        self.bind_all("<Control-m>", lambda _e: (self._listen_voice(), "break"))
        self.bind_all("<Control-M>", lambda _e: (self._listen_voice(), "break"))
        self.bind_all("<Control-k>", lambda _e: (self._open_command_palette(), "break"))
        self.bind_all("<Control-K>", lambda _e: (self._open_command_palette(), "break"))
        self.bind_all("<Escape>", lambda _e: (self._stop_all(), "break"))
        self._start_global_hotkey()
        self._start_wake_loop()
        if self._init_error:
            self._add_bubble("friday", f"Setup needed: {self._init_error}")
        self._add_bubble("friday", "Welcome, Boss.")
        threading.Thread(target=self._speak_text, args=("Welcome, Boss.", "en"), daemon=True).start()
        self._animate_hud()
        self.protocol("WM_DELETE_WINDOW", self._on_close)

    def _build_system_instruction(self) -> str:
        parts = [SYSTEM_INSTRUCTION]
        if self.memory.get("facts"):
            parts.append("Facts: " + "; ".join(self.memory["facts"][-12:]))
        if self.mistakes.get("rules"):
            parts.append("Lessons learned (always obey): " + "; ".join(self.mistakes["rules"][-12:]))
        return "\n".join(parts)

    def _learn_mistake(self, rule: str, prompt: str = "", reply: str = ""):
        rule = rule.strip()
        if not rule:
            return
        rules = self.mistakes.setdefault("rules", [])
        if rule not in rules:
            rules.append(rule)
        self.mistakes.setdefault("retries", []).append({"ts": datetime.now().isoformat(timespec="seconds"), "prompt": prompt, "reply": reply, "rule": rule})
        _save_json(MISTAKES_PATH, self.mistakes)

    def _play_click(self):
        if self.sound_fx_enabled and self._click_sound:
            try:
                self._click_sound.play()
            except Exception:
                pass

    def _make_inline_bar(self, parent, title: str, initial_val: int, accent: str, on_change):
        h = self.hud
        box = tk.Frame(parent, bg=h["panel_alt"], highlightbackground=accent, highlightthickness=1)
        hdr = tk.Frame(box, bg=h["panel_alt"])
        hdr.pack(fill="x", padx=8, pady=(4, 1))
        lbl = tk.Label(hdr, text=f"{title}  {initial_val}%", bg=h["panel_alt"], fg=accent, font=("Consolas", 9, "bold"), anchor="w")
        lbl.pack(side="left")

        row = tk.Frame(box, bg=h["panel_alt"])
        row.pack(fill="x", padx=8, pady=(0, 5))

        track_wrap = tk.Frame(row, bg=h["panel"], highlightbackground=accent, highlightthickness=1)
        track_wrap.pack(side="left", fill="x", expand=True)

        bar = tk.Canvas(track_wrap, height=18, bg=h["panel"], highlightthickness=0, bd=0, cursor="sb_h_double_arrow")
        bar.pack(fill="x", expand=True)

        state = {"val": max(0, min(100, int(initial_val)))}

        def _redraw_bar(event=None):
            w = max(40, bar.winfo_width())
            ch = max(14, bar.winfo_height())
            pct = state["val"] / 100.0
            fill_w = max(0, int(w * pct))
            thumb_w = 12
            thumb_x = max(0, min(w - thumb_w, int(fill_w - thumb_w * 0.5)))
            bar.delete("all")
            bar.create_rectangle(0, 0, fill_w, ch, fill=accent, outline="")
            bar.create_rectangle(thumb_x, 1, thumb_x + thumb_w, ch - 1, fill=h["text"], outline=h["bg"], width=1)

        def _set_val(val, notify=True):
            v = max(0, min(100, int(val)))
            state["val"] = v
            lbl.config(text=f"{title}  {v}%")
            _redraw_bar()
            if notify:
                on_change(v)

        def _val_from_event(ev):
            w = max(1, bar.winfo_width())
            return (ev.x / w) * 100.0

        bar.bind("<Configure>", _redraw_bar)
        bar.bind("<Button-1>", lambda ev: _set_val(_val_from_event(ev), notify=True))
        bar.bind("<B1-Motion>", lambda ev: _set_val(_val_from_event(ev), notify=True))

        tk.Button(
            row, text="-", bg=h["panel"], fg=h["text"], activebackground=accent, activeforeground=h["bg"],
            bd=0, width=2, font=("Consolas", 9, "bold"), cursor="hand2",
            command=lambda: _set_val(state["val"] - 5, notify=True),
        ).pack(side="left", padx=(6, 2))
        tk.Button(
            row, text="+", bg=h["panel"], fg=accent, activebackground=accent, activeforeground=h["bg"],
            bd=0, width=2, font=("Consolas", 9, "bold"), cursor="hand2",
            command=lambda: _set_val(state["val"] + 5, notify=True),
        ).pack(side="left")

        _redraw_bar()
        return box, lbl, _set_val

    def _on_volume_slider(self, value: int):
        self.vol_pct = value
        if self._vol_job is not None:
            self.after_cancel(self._vol_job)
        self._vol_job = self.after(90, lambda v=value: threading.Thread(target=_set_volume_percent, kwargs={"level": v}, daemon=True).start())

    def _on_brightness_slider(self, value: int):
        self.bri_pct = value
        if self._bri_job is not None:
            self.after_cancel(self._bri_job)
        self._bri_job = self.after(120, lambda v=value: threading.Thread(target=_set_brightness, kwargs={"level": v}, daemon=True).start())

    def _sync_level_controls(self, vol: int | None = None, bri: int | None = None):
        if vol is not None and hasattr(self, "vol_set"):
            self.vol_pct = vol
            self.vol_set(vol, notify=False)
        if bri is not None and hasattr(self, "bri_set"):
            self.bri_pct = bri
            self.bri_set(bri, notify=False)

    def _build_hud_layout(self):
        h = self.hud
        self.configure(fg_color=h["bg"])
        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(0, weight=1)

        stage_h = STAGE_HEIGHTS.get(self.stage_height_key, 388)
        self.stage = tk.Canvas(self, height=stage_h, bg=h["bg"], highlightthickness=0)
        self.stage.grid(row=0, column=0, padx=16, pady=(14, 8), sticky="ew")
        self.stage.bind("<Configure>", self._draw_stage)

        self.dots_btn = tk.Button(
            self.stage, text="⋮", bg=h["panel_alt"], fg=h["cyan"],
            activebackground=h["line"], activeforeground="#FFFFFF",
            bd=0, font=("Segoe UI", 18, "bold"), width=3, cursor="hand2",
            command=self._toggle_menu,
        )

        self.vol_pct = _get_volume_percent() if _get_volume_percent() is not None else 78
        self.bri_pct = _get_brightness_percent() if _get_brightness_percent() is not None else 70

        self.vol_box, self.vol_lbl, self.vol_set = self._make_inline_bar(
            self.stage, "VOLUME", self.vol_pct, h["cyan"], self._on_volume_slider
        )
        self.bri_box, self.bri_lbl, self.bri_set = self._make_inline_bar(
            self.stage, "BRIGHTNESS", self.bri_pct, h["teal"], self._on_brightness_slider
        )

        self.workspace = ctk.CTkFrame(self, fg_color="transparent")
        self.workspace.grid(row=1, column=0, padx=16, pady=(0, 10), sticky="nsew")
        self.workspace.grid_columnconfigure(1, weight=1)
        self.workspace.grid_rowconfigure(0, weight=1)

        self.points_panel = ctk.CTkFrame(self.workspace, width=296, fg_color=h["panel"], corner_radius=12, border_width=1, border_color=h["line"])
        self.points_panel.grid(row=0, column=0, padx=(0, 12), sticky="ns")
        ctk.CTkLabel(self.points_panel, text="TELEMETRY // KEY POINTS", font=ctk.CTkFont(family="Consolas", size=11, weight="bold"), text_color=h["cyan"]).pack(anchor="w", padx=14, pady=(12, 4))
        self.points_box = ctk.CTkTextbox(self.points_panel, fg_color="transparent", text_color=h["text"], font=ctk.CTkFont(family=self.font_family, size=13), wrap="word", state="disabled", border_width=0)
        self.points_box.pack(fill="both", expand=True, padx=12, pady=(0, 12))

        self.chat_scroll = ctk.CTkScrollableFrame(self.workspace, fg_color=h["panel"], corner_radius=12, border_width=1, border_color=h["line"])
        self.chat_scroll.grid(row=0, column=1, sticky="nsew")

        self.dock = ctk.CTkFrame(self, fg_color=h["panel_alt"], corner_radius=14, border_width=1, border_color=h["teal"])
        self.dock.grid(row=2, column=0, padx=16, pady=(0, 14), sticky="ew")
        self.dock.grid_columnconfigure(0, weight=1)

        self.entry = ctk.CTkEntry(
            self.dock, placeholder_text="Command FRIDAY... (open settings, play track, set volume to 75, set brightness to 60)",
            height=44, border_width=0, fg_color="transparent", text_color=h["text"],
            font=ctk.CTkFont(family=self.font_family, size=self.bubble_font_size),
        )
        self.entry.grid(row=0, column=0, padx=(16, 8), pady=6, sticky="ew")
        self.entry.bind("<Return>", lambda _e: (self._play_click(), self._send_text()))
        self.entry.bind("<Up>", self._hist_up)
        self.entry.bind("<Down>", self._hist_down)

        self.stop_btn = ctk.CTkButton(self.dock, text="Stop", width=64, height=34, fg_color=h["panel"], hover_color=h["line"], command=lambda: (self._play_click(), self._stop_all()))
        self.stop_btn.grid(row=0, column=1, padx=(0, 6))
        self.mic_btn = ctk.CTkButton(self.dock, text="Speak", width=84, height=34, fg_color=h["cyan"], hover_color="#7DD3FC", text_color=h["bg"], font=ctk.CTkFont(weight="bold"), command=lambda: (self._play_click(), self._listen_voice()))
        self.mic_btn.grid(row=0, column=2, padx=(0, 6))
        self.send_btn = ctk.CTkButton(self.dock, text="Send", width=78, height=34, fg_color=h["coral"], hover_color=h["peach"], text_color=h["bg"], font=ctk.CTkFont(weight="bold"), command=lambda: (self._play_click(), self._send_text()))
        self.send_btn.grid(row=0, column=3, padx=(0, 10))

        self._init_orb_and_eq()
        self._build_popup_menu()

    def _draw_stage(self, event=None):
        h = self.hud
        w = max(620, self.stage.winfo_width())
        sh = STAGE_HEIGHTS.get(self.stage_height_key, 388)
        self.stage.configure(height=sh)
        self.stage.delete("chrome")

        for gx in range(28, w - 16, 36):
            self.stage.create_line(gx, 12, gx, sh - 12, fill=h["grid"], width=1, tags="chrome")
        for gy in range(20, sh - 12, 36):
            self.stage.create_line(16, gy, w - 16, gy, fill=h["grid"], width=1, tags="chrome")

        self.stage.create_polygon(
            24, 8, w - 92, 8, w - 12, 88, w - 12, sh - 22, w - 26, sh - 8, 24, sh - 8, 8, sh - 24, 8, 24,
            fill="", outline=h["line"], width=2, tags="chrome",
        )
        self.stage.create_line(w - 144, 8, w - 92, 8, w - 12, 88, fill=h["coral"], width=3, tags="chrome")
        self.stage.create_text(28, 28, text="START_  FRIDAY HUD", anchor="w", fill=h["cyan"], font=("Consolas", 13, "bold"), tags="chrome")
        self.stage.create_text(28, 50, text="WAKE: ON  ·  F1 SHORTCUTS  ·  CTRL+K PALETTE", anchor="w", fill=h["muted"], font=("Consolas", 9), tags="chrome")
        self.stage_meta_id = self.stage.create_text(28, sh - 24, text="MODE: IDLE  ·  EQ: IDLE  ·  0ms", anchor="w", fill=h["peach"], font=("Consolas", 10, "bold"), tags="chrome")
        self.eq_title_id = self.stage.create_text(w - 66, 28, text=self._track_label, anchor="e", fill=h["pink"], font=("Consolas", 10, "bold"), tags="chrome")
        self.dots_btn.place(x=w - 58, y=14)

        self._orb_cx = 148
        self._orb_cy = int(sh * 0.56)

        mid_x = 292
        card_w = 248
        if self.show_telemetry:
            self.stage.create_rectangle(mid_x, 66, mid_x + card_w, sh - 46, fill=h["panel"], outline=h["line"], width=1, tags="chrome")
            self.stage.create_text(mid_x + 14, 86, text="SYS TELEMETRY", anchor="w", fill=h["cyan"], font=("Consolas", 10, "bold"), tags="chrome")
            self.sys_stats_id = self.stage.create_text(mid_x + 14, 108, text="CPU --%  ·  RAM --%", anchor="w", fill=h["text"], font=("Consolas", 9), tags="chrome")
            self.loop_dev_id = self.stage.create_text(mid_x + 14, 128, text=f"AUDIO: {self.loopback.device_name}", anchor="w", fill=h["muted"], font=("Consolas", 9), tags="chrome")
            self.vol_box.place(x=mid_x + 12, y=146, width=card_w - 24, height=62)
            self.bri_box.place(x=mid_x + 12, y=218, width=card_w - 24, height=62)
            eq_x0 = mid_x + card_w + 22
        else:
            self.vol_box.place_forget()
            self.bri_box.place_forget()
            eq_x0 = mid_x

        eq_x1 = w - 30
        eq_y0 = 66
        eq_w = max(240, eq_x1 - eq_x0)
        cols, rows = 16, 8
        self.stage.create_rectangle(eq_x0 - 8, eq_y0 - 8, eq_x1 + 8, sh - 46, fill=h["panel"], outline=h["line"], width=1, tags="chrome")

        cell_w = eq_w / cols
        gap_x = max(3.0, cell_w * 0.22)
        sub_h = 34
        eq_bottom = sh - 46 - sub_h - 14
        cell_h = max(7, min(14, (eq_bottom - eq_y0) // rows))
        gap_y = 3
        self.stage.delete("eq_cells")
        self.stage.delete("sub_bars")
        self._eq_cells = []
        row_colors = [h["coral"], h["pink"], h["peach"], h["peach"], h["teal"], h["teal"], h["cyan"], h["cyan"]]
        for c in range(cols):
            col_cells = []
            x0 = eq_x0 + c * cell_w + gap_x * 0.5
            x1 = eq_x0 + (c + 1) * cell_w - gap_x * 0.5
            for r in range(rows):
                y0 = eq_y0 + r * (cell_h + gap_y)
                y1 = y0 + cell_h
                rect = self.stage.create_rectangle(x0, y0, x1, y1, fill=h["panel_alt"], outline="", tags="eq_cells")
                col_cells.append((rect, row_colors[r]))
            self._eq_cells.append(col_cells)

        bar_count = 56
        bar_y0 = eq_bottom + 9
        bar_y1 = sh - 52
        self._sub_bars = []
        for i in range(bar_count):
            bx = eq_x0 + (i / max(1, bar_count - 1)) * eq_w
            line = self.stage.create_line(bx, bar_y0, bx, bar_y1, fill=h["line"], width=2, capstyle="round", tags="sub_bars")
            self._sub_bars.append((line, bx, bar_y0, bar_y1))

        self._welcome_bg = self.stage.create_rectangle(16, 12, w - 16, sh - 12, fill=h["bg"], outline=h["cyan"], width=2, tags="welcome")
        self._welcome_txt = self.stage.create_text(w * 0.5, sh * 0.46, text="WELCOME, BOSS", fill=h["cyan"], font=(self.font_family, 34, "bold"), tags="welcome")
        self._welcome_sub = self.stage.create_text(w * 0.5, sh * 0.62, text="FRIDAY HUD ONLINE  ·  READY", fill=h["teal"], font=("Consolas", 11, "bold"), tags="welcome")

    def _init_orb_and_eq(self):
        h = self.hud
        self._orb_cx, self._orb_cy, self._yaw = 148, 210, 0.0
        n, g = 180, math.pi * (3 - math.sqrt(5))
        self._pts = [
            (
                math.sqrt(max(0.0, 1 - (1 - i / (n - 1) * 2) ** 2)) * math.cos(g * i),
                1 - i / (n - 1) * 2,
                math.sqrt(max(0.0, 1 - (1 - i / (n - 1) * 2) ** 2)) * math.sin(g * i),
            )
            for i in range(n)
        ]
        self._orb_dots = [self.stage.create_oval(0, 0, 3, 3, fill=h["cyan"], outline="", tags="orb") for _ in range(n)]
        self._arcs = [
            self.stage.create_arc(0, 0, 1, 1, start=i * 90, extent=64, style="arc", outline=h["cyan"] if i % 2 == 0 else h["teal"], width=3, tags="orb")
            for i in range(4)
        ]
        self._eq_levels = [0.0] * 16
        self._eq_cells = []
        self._sub_bars = []

    def _build_popup_menu(self):
        h = self.hud
        self.popup = tk.Frame(self, bg=h["panel_alt"], highlightbackground=h["cyan"], highlightthickness=1)
        for title, subtitle, attr_name in MENU_META:
            fn = getattr(self, attr_name)
            row = tk.Frame(self.popup, bg=h["panel_alt"], cursor="hand2")
            row.pack(fill="x", padx=2, pady=1)
            lbl_t = tk.Label(row, text=title, bg=h["panel_alt"], fg=h["text"], anchor="w", font=("Segoe UI", 10, "bold"))
            lbl_t.pack(fill="x", padx=12, pady=(5, 0))
            lbl_s = tk.Label(row, text=subtitle, bg=h["panel_alt"], fg=h["muted"], anchor="w", font=("Consolas", 8))
            lbl_s.pack(fill="x", padx=12, pady=(0, 5))
            for w in (row, lbl_t, lbl_s):
                w.bind("<Button-1>", lambda _e, f=fn: (self._play_click(), self._toggle_menu(), f()))
                w.bind("<Enter>", lambda _e, widgets=(row, lbl_t, lbl_s), bg=h["line"]: [x.configure(bg=bg) for x in widgets])
                w.bind("<Leave>", lambda _e, widgets=(row, lbl_t, lbl_s), bg=h["panel_alt"]: [x.configure(bg=bg) for x in widgets])

    def _open_customize_modal(self):
        h = self.hud
        win = ctk.CTkToplevel(self)
        win.title("Customize FRIDAY HUD")
        win.geometry("450x480")
        win.configure(fg_color=h["bg"])

        ctk.CTkLabel(win, text="HUD APPEARANCE", font=ctk.CTkFont(family="Consolas", size=14, weight="bold"), text_color=h["cyan"]).pack(anchor="w", padx=20, pady=(16, 2))
        ctk.CTkLabel(win, text="Changes apply immediately to colors, fonts, and stage layout.", font=ctk.CTkFont(family="Segoe UI", size=12), text_color=h["muted"]).pack(anchor="w", padx=20, pady=(0, 12))

        ctk.CTkLabel(win, text="COLOR PRESET", font=ctk.CTkFont(family="Consolas", size=10, weight="bold"), text_color=h["teal"]).pack(anchor="w", padx=20, pady=(4, 4))
        preset_var = ctk.StringVar(value=self.hud_preset)
        ctk.CTkSegmentedButton(win, values=list(HUD_PRESETS.keys()), variable=preset_var).pack(fill="x", padx=20)

        ctk.CTkLabel(win, text="TYPOGRAPHY", font=ctk.CTkFont(family="Consolas", size=10, weight="bold"), text_color=h["teal"]).pack(anchor="w", padx=20, pady=(12, 4))
        font_var = ctk.StringVar(value=self.font_style_name)
        ctk.CTkSegmentedButton(win, values=list(FONT_STYLES.keys()), variable=font_var).pack(fill="x", padx=20)

        ctk.CTkLabel(win, text="STAGE HEIGHT", font=ctk.CTkFont(family="Consolas", size=10, weight="bold"), text_color=h["teal"]).pack(anchor="w", padx=20, pady=(12, 4))
        height_var = ctk.StringVar(value=self.stage_height_key)
        ctk.CTkSegmentedButton(win, values=list(STAGE_HEIGHTS.keys()), variable=height_var).pack(fill="x", padx=20)

        rings_var = tk.BooleanVar(value=self.show_rings)
        wave_var = tk.BooleanVar(value=self.show_wave)
        tele_var = tk.BooleanVar(value=self.show_telemetry)
        ctk.CTkCheckBox(win, text="Show Orbital Rings", variable=rings_var).pack(anchor="w", padx=20, pady=(16, 4))
        ctk.CTkCheckBox(win, text="Show Audio Bars", variable=wave_var).pack(anchor="w", padx=20, pady=4)
        ctk.CTkCheckBox(win, text="Show Telemetry & Controls", variable=tele_var).pack(anchor="w", padx=20, pady=4)

        def _apply():
            self.hud_preset = preset_var.get()
            self.hud = HUD_PRESETS.get(self.hud_preset, HUD_PRESETS["Aether"])
            self.font_style_name = font_var.get()
            self.font_family = FONT_STYLES.get(self.font_style_name, "Segoe UI")
            self.stage_height_key = height_var.get()
            self.show_rings = bool(rings_var.get())
            self.show_wave = bool(wave_var.get())
            self.show_telemetry = bool(tele_var.get())
            self.prefs.update({
                "hud_preset": self.hud_preset,
                "font_style": self.font_style_name,
                "stage_height": self.stage_height_key,
                "show_rings": self.show_rings,
                "show_wave": self.show_wave,
                "show_telemetry": self.show_telemetry,
            })
            _save_json(PREFS_PATH, self.prefs)
            self.popup.place_forget()
            for child in list(self.winfo_children()):
                child.destroy()
            self._build_hud_layout()
            win.destroy()

        ctk.CTkButton(win, text="Apply & Save", fg_color=h["cyan"], text_color=h["bg"], font=ctk.CTkFont(weight="bold"), command=_apply).pack(pady=18)

    def _toggle_menu(self):
        self._play_click()
        if self._menu_job:
            self.after_cancel(self._menu_job)
        self._menu_open = not self._menu_open
        if self._menu_open:
            self.popup.lift()
        self._step_menu()

    def _step_menu(self):
        target = 1.0 if self._menu_open else 0.0
        self._menu_progress += (target - self._menu_progress) * 0.45
        if abs(target - self._menu_progress) < 0.05:
            self._menu_progress = target
        p = 1.0 - (1.0 - self._menu_progress) ** 3
        if p <= 0.02 and not self._menu_open:
            self.popup.place_forget()
            self._menu_job = None
            return
        w = self.winfo_width()
        self.popup.place(x=w - 22, y=int(56 + 8 * p), width=int(215 + 45 * p), height=max(32, int(336 * p)), anchor="ne")
        if self._menu_progress != target:
            self._menu_job = self.after(12, self._step_menu)
        else:
            self._menu_job = None

    def _animate_hud(self):
        if self._closing:
            return
        h = self.hud
        now = time.perf_counter()
        dt = min(now - self._last_frame_ts, 0.05)
        self._last_frame_ts = now

        if psutil is not None and (now - self._last_sys_ts) > 2.0:
            self._last_sys_ts = now
            try:
                self._cpu_pct = int(psutil.cpu_percent(interval=None))
                self._ram_pct = int(psutil.virtual_memory().percent)
            except Exception:
                pass
        if hasattr(self, "sys_stats_id") and self.show_telemetry:
            try:
                self.stage.itemconfig(self.sys_stats_id, text=f"CPU {self._cpu_pct}%  ·  RAM {self._ram_pct}%")
                self.stage.itemconfig(self.loop_dev_id, text=f"AUDIO: {self.loopback.device_name}")
            except tk.TclError:
                pass

        if self._timer_end > 0 and now >= self._timer_end:
            self._timer_end = 0.0
            threading.Thread(target=self._speak_text, args=("Timer finished, Boss.", "en"), daemon=True).start()

        speaking = bool(self.mode == "SPEAKING" and self._audio_series)
        recording = bool(self.mode == "LISTENING")
        amp_target = (
            self._audio_series[min(len(self._audio_series) - 1, int(((now - self._audio_play_start) / max(0.1, self._audio_duration)) * len(self._audio_series)))]
            if speaking
            else (max(0.32, self._mic_level) if recording else (0.48 if self.mode == "THINKING" else 0.12 + 0.04 * math.sin(now * 2.0)))
        )
        self._smooth_amp += (amp_target - self._smooth_amp) * min(1.0, dt * 13.0)
        self._yaw += dt * (0.8 + self._smooth_amp * 2.2)

        cx, cy = getattr(self, "_orb_cx", 148), getattr(self, "_orb_cy", 210)
        r_arc = 86 + self._smooth_amp * 6
        for i, arc in enumerate(self._arcs):
            if self.show_rings:
                self.stage.coords(arc, cx - r_arc, cy - r_arc, cx + r_arc, cy + r_arc)
                self.stage.itemconfig(arc, start=(self._yaw * 46 + i * 90) % 360, state="normal")
            else:
                self.stage.itemconfig(arc, state="hidden")

        cos_y, sin_y = math.cos(self._yaw), math.sin(self._yaw)
        rad = 64 * (0.96 + self._smooth_amp * 0.14)
        for i, (x, y, z) in enumerate(self._pts):
            xr, zr = x * cos_y - z * sin_y, x * sin_y + z * cos_y
            d = (zr + 1.0) * 0.5
            sx, sy = cx + xr * rad, cy + y * rad
            dot_r = 1.0 + d * 2.2
            self.stage.coords(self._orb_dots[i], sx - dot_r, sy - dot_r, sx + dot_r, sy + dot_r)
            self.stage.itemconfig(self._orb_dots[i], fill=h["cyan"] if d > 0.58 else (h["teal"] if i % 4 == 0 else h["line"]))

        loop_active, loop_bands = self.loopback.snapshot()
        rows = 8
        for c, col_cells in enumerate(self._eq_cells):
            if recording:
                center_dist = abs(c - 7.5) / 7.5
                pulse = 0.45 + 0.55 * abs(math.sin(now * 16.0 + c * 1.15))
                target = min(1.0, max(0.08, self._mic_level * (1.25 - 0.5 * center_dist) * pulse))
            elif loop_active and loop_bands:
                pulse = 0.72 + 0.42 * math.sin(now * 11.0 + c * 0.85)
                target = min(1.0, loop_bands[c % len(loop_bands)] * 1.35 * pulse)
            elif speaking:
                pulse = 0.35 + 0.65 * abs(math.sin(now * 9.5 + c * 0.78))
                target = min(1.0, self._smooth_amp * 1.25 * pulse)
            else:
                target = 0.0
            self._eq_levels[c] += (target - self._eq_levels[c]) * 0.46
            lit = int(round(self._eq_levels[c] * rows)) if (recording or loop_active or speaking) else 0
            for r, (rect, active_col) in enumerate(col_cells):
                is_on = (rows - r) <= lit and lit > 0
                self.stage.itemconfig(rect, fill=active_col if is_on else h["panel_alt"])

        n_bars = len(self._sub_bars)
        active_any = recording or loop_active or speaking
        for i, (line, bx, bar_y0, bar_y1) in enumerate(self._sub_bars):
            if not self.show_wave:
                self.stage.itemconfig(line, state="hidden")
                continue
            pos = (i / max(1, n_bars - 1)) * (len(self._eq_levels) - 1)
            idx = min(len(self._eq_levels) - 2, int(pos))
            frac = pos - idx
            mag = self._eq_levels[idx] * (1.0 - frac) + self._eq_levels[idx + 1] * frac
            ripple = 0.65 + 0.45 * abs(math.sin(now * 12.0 + i * 0.52))
            span_h = max(4.0, (bar_y1 - bar_y0) * min(1.0, mag * 1.45 * ripple)) if active_any else (4.0 + 3.5 * abs(math.sin(now * 2.8 + i * 0.4)))
            mid_y = (bar_y0 + bar_y1) * 0.5
            self.stage.coords(line, bx, mid_y - span_h * 0.5, bx, mid_y + span_h * 0.5)
            col = h["coral"] if recording else (h["teal"] if loop_active else (h["cyan"] if speaking else h["muted"]))
            self.stage.itemconfig(line, fill=col, state="normal")

        elapsed_w = now - self._welcome_start
        if elapsed_w < 2.4:
            state = "normal" if elapsed_w < 1.9 else "hidden"
            for item in (getattr(self, "_welcome_bg", None), getattr(self, "_welcome_txt", None), getattr(self, "_welcome_sub", None)):
                if item is not None:
                    self.stage.itemconfig(item, state=state)
        else:
            self.stage.delete("welcome")

        eq_src = "MIC" if recording else (self.loopback.status if loop_active else ("TTS" if speaking else self.loopback.status))
        if hasattr(self, "stage_meta_id"):
            self.stage.itemconfig(self.stage_meta_id, text=f"MODE: {self.mode}  ·  EQ: {eq_src}  ·  {self._latency_ms}ms")
        if hasattr(self, "eq_title_id"):
            top_label = "MIC LIVE" if recording else (self._track_label if loop_active else ("TTS ACTIVE" if speaking else f"EQ · {self.loopback.status}"))
            self.stage.itemconfig(self.eq_title_id, text=top_label)
        self.after(18, self._animate_hud)

    def _start_global_hotkey(self):
        if os.name != "nt":
            return
        def _run():
            u32 = ctypes.windll.user32
            if not u32.RegisterHotKey(None, 9001, 0x0002 | 0x0001, 0x20):
                return
            msg = wintypes.MSG()
            try:
                while not self._closing:
                    if u32.PeekMessageW(ctypes.byref(msg), None, 0, 0, 1) and msg.message == 0x0312:
                        self.after(0, lambda: self._restore() if self.state() == "iconic" or not self.winfo_viewable() else (self._minimize_to_tray() if self.state() != "zoomed" else None))
                    else:
                        time.sleep(0.08)
            finally:
                try: u32.UnregisterHotKey(None, 9001)
                except Exception: pass
        threading.Thread(target=_run, daemon=True).start()

    def _start_wake_loop(self):
        def _run():
            calibrated = False
            while not self._closing:
                if self.is_busy:
                    time.sleep(0.25)
                    continue
                try:
                    with sr.Microphone() as src:
                        if not calibrated:
                            self.recognizer.adjust_for_ambient_noise(src, duration=0.35)
                            calibrated = True
                        audio = self.recognizer.listen(src, timeout=2.5, phrase_time_limit=3.0)
                    if np is not None and audio.frame_data:
                        arr = np.frombuffer(audio.frame_data, dtype=np.int16).astype(np.float32)
                        if arr.size:
                            self._mic_level = min(1.0, float(np.sqrt(np.mean(arr ** 2))) / 4500.0)
                    heard = _normalize_voice_command(self.recognizer.recognize_google(audio, language="en-IN").lower(), self.mistakes.get("stt_fixes"), self.stt_train.get("aliases"))
                    if any(w in heard for w in ("hey friday", "ok friday", "hi friday", "friday")):
                        if self.sound_fx_enabled and self._wake_sound:
                            try: self._wake_sound.play()
                            except Exception: pass
                        self.after(0, self._listen_voice)
                        time.sleep(2.0)
                except Exception:
                    self._mic_level *= 0.6
                    time.sleep(0.15)
        threading.Thread(target=_run, daemon=True).start()

    def _restore(self):
        self.deiconify()
        if self.state() == "iconic":
            self.state("normal")
        _apply_window_taskbar_icon(self)
        self.lift()
        self.focus_force()

    def _ensure_tray_icon(self, ico=None):
        if pystray is None or Image is None or self._tray_icon is not None:
            return
        p = ico or _ensure_icon_ico()
        if not p or not os.path.exists(p):
            return
        menu = pystray.Menu(
            pystray.MenuItem("Open FRIDAY", lambda *_: self.after(0, self._restore), default=True),
            pystray.MenuItem("Exit", lambda *_: self.after(0, self._on_close)),
        )
        self._tray_icon = pystray.Icon("FRIDAY", Image.open(p), "FRIDAY", menu)
        threading.Thread(target=self._tray_icon.run, daemon=True).start()

    def _minimize_to_tray(self):
        self._persist()
        self._ensure_tray_icon()
        self.withdraw()

    def _toggle_topmost(self):
        self.always_on_top = not self.always_on_top
        self.attributes("-topmost", self.always_on_top)
        self._persist()

    def _toggle_startup(self):
        self.run_on_startup = not self.run_on_startup
        startup_cmd = os.path.join(os.path.expandvars(r"%AppData%\Microsoft\Windows\Start Menu\Programs\Startup"), "FRIDAY_HUD.cmd")
        if self.run_on_startup:
            target = sys.executable if getattr(sys, "frozen", False) else os.path.abspath(__file__)
            line = f'@start "" "{target}"\r\n' if getattr(sys, "frozen", False) else f'@start "" "{shutil.which("pythonw.exe") or sys.executable}" "{target}"\r\n'
            with open(startup_cmd, "w", encoding="utf-8") as f:
                f.write(line)
        elif os.path.exists(startup_cmd):
            os.remove(startup_cmd)
        self._persist()

    def _clear_chat(self):
        self._stop_all()
        for c in self.chat_scroll.winfo_children():
            c.destroy()
        self._set_points([])

    def _open_shortcuts_modal(self):
        h = self.hud
        win = ctk.CTkToplevel(self)
        win.title("FRIDAY Shortcuts")
        win.geometry("580x500")
        win.configure(fg_color=h["bg"])
        sc = ctk.CTkScrollableFrame(win, fg_color=h["panel"], border_width=1, border_color=h["cyan"])
        sc.pack(fill="both", expand=True, padx=14, pady=14)
        for sec, items in SHORTCUTS_GUIDE:
            ctk.CTkLabel(sc, text=sec.upper(), font=ctk.CTkFont(family="Consolas", size=12, weight="bold"), text_color=h["cyan"]).pack(anchor="w", padx=10, pady=(10, 2))
            for line in items:
                ctk.CTkLabel(sc, text=f"  {line}", font=ctk.CTkFont(family="Consolas", size=12), text_color=h["text"]).pack(anchor="w", padx=12, pady=1)

    def _open_command_palette(self):
        h = self.hud
        win = ctk.CTkToplevel(self)
        win.title("Command Palette")
        win.geometry("420x300")
        win.configure(fg_color=h["bg"])
        for label, cmd in [
            ("Play Music", "play music"),
            ("Open Settings", "open settings"),
            ("Read Screen", "look at my screen"),
            ("Volume 100%", "set volume to 100"),
            ("Brightness 100%", "set brightness to 100"),
        ]:
            ctk.CTkButton(win, text=label, anchor="w", fg_color=h["panel_alt"], command=lambda c=cmd, w=win: (w.destroy(), self._run_cmd(c))).pack(fill="x", padx=14, pady=5)

    def _run_cmd(self, text: str):
        self.entry.delete(0, "end")
        self.entry.insert(0, text)
        self._send_text()

    def _hist_up(self, _e):
        if self._history and self._history_idx > 0:
            self._history_idx -= 1
            self.entry.delete(0, "end")
            self.entry.insert(0, self._history[self._history_idx])
            return "break"

    def _hist_down(self, _e):
        if self._history and self._history_idx < len(self._history) - 1:
            self._history_idx += 1
            self.entry.delete(0, "end")
            self.entry.insert(0, self._history[self._history_idx])
            return "break"

    def _stop_all(self):
        self._turn_token += 1
        self._cancel_listen.set()
        self._mic_level = 0.0
        self._audio_series = []
        self._track_label = "IDLE EQ"
        try:
            if self.voice_channel:
                self.voice_channel.stop()
        except Exception:
            pass
        self.mode = "IDLE"
        self.is_busy = False
        self.mic_btn.configure(state="normal")
        self.send_btn.configure(state="normal")

    def _listen_voice(self):
        if self.is_busy:
            return
        self._stop_all()
        self._cancel_listen.clear()
        self.mode, self.is_busy = "LISTENING", True
        self.mic_btn.configure(state="disabled")
        self.send_btn.configure(state="disabled")
        threading.Thread(target=self._voice_worker, daemon=True).start()

    def _voice_worker(self):
        try:
            with sr.Microphone() as src:
                self.recognizer.adjust_for_ambient_noise(src, duration=0.25)
                audio = self.recognizer.listen(src, timeout=16, phrase_time_limit=45)
            if self._cancel_listen.is_set():
                return
            if np is not None and audio.frame_data:
                arr = np.frombuffer(audio.frame_data, dtype=np.int16).astype(np.float32)
                if arr.size:
                    self._mic_level = min(1.0, float(np.sqrt(np.mean(arr ** 2))) / 4200.0)
            spoken = ""
            for code in ("en-IN", "hi-IN", "en-US"):
                try:
                    txt = self.recognizer.recognize_google(audio, language=code).strip()
                    if txt:
                        spoken = txt
                        break
                except sr.UnknownValueError:
                    continue
            if not spoken:
                raise sr.UnknownValueError()
            spoken = _normalize_voice_command(spoken, self.mistakes.get("stt_fixes"), self.stt_train.get("aliases"))
            self.stt_train.setdefault("samples", []).append({"ts": datetime.now().isoformat(timespec="seconds"), "text": spoken})
            del self.stt_train["samples"][-80:]
            _save_json(STT_TRAIN_PATH, self.stt_train)
            self._mic_level = 0.0
            self.after(0, lambda: setattr(self, "mode", "THINKING"))
            self._process_turn(spoken, is_voice=True, is_retry=False)
        except Exception as exc:
            if not self._cancel_listen.is_set():
                self.after(0, self._add_bubble, "friday", f"Voice error: {exc}")
        finally:
            self._mic_level = 0.0
            self.after(0, self._stop_all)

    def _send_text(self):
        if self.is_busy:
            return
        msg = self.entry.get().strip()
        if not msg:
            return
        self.entry.delete(0, "end")
        self.mode, self.is_busy = "THINKING", True
        self.mic_btn.configure(state="disabled")
        self.send_btn.configure(state="disabled")
        threading.Thread(target=self._process_turn, args=(msg, False, False), daemon=True).start()

    def _add_bubble(self, role: str, text: str, retry_prompt: str | None = None) -> ctk.CTkLabel:
        h = self.hud
        is_user = role == "user"
        clean = _clean_display_text(text)
        row = ctk.CTkFrame(self.chat_scroll, fg_color="transparent")
        row.pack(fill="x", pady=5, padx=6)
        b = ctk.CTkFrame(row, fg_color=h["user_bg"] if is_user else h["ai_bg"], corner_radius=12, border_width=1, border_color=h["cyan"] if is_user else h["line"])
        b.pack(side="right" if is_user else "left", padx=(80, 4) if is_user else (4, 80))
        hdr = ctk.CTkFrame(b, fg_color="transparent")
        hdr.pack(fill="x", padx=12, pady=(6, 0))
        if self.show_timestamps:
            ctk.CTkLabel(hdr, text=f"{'YOU' if is_user else 'FRIDAY'} · {datetime.now().strftime('%H:%M')}", font=ctk.CTkFont(family="Consolas", size=10), text_color=h["muted"]).pack(side="left")
        lbl = ctk.CTkLabel(b, text=clean, justify="left", anchor="w", wraplength=self.bubble_max_width, text_color=h["text"], font=ctk.CTkFont(family=self.font_family, size=self.bubble_font_size))
        lbl.pack(padx=12, pady=(3, 10), anchor="w")
        if not is_user and retry_prompt:
            ctk.CTkButton(hdr, text="Fix", width=38, height=18, fg_color=h["panel_alt"], command=lambda p=retry_prompt, t=clean: (self._learn_mistake(f"Re-check '{p[:50]}'", p, t), self._run_cmd(p))).pack(side="right")
        self.after(70, lambda: self.chat_scroll._parent_canvas.yview_moveto(1.0))
        return lbl

    def _set_points(self, lines):
        self.points_box.configure(state="normal")
        self.points_box.delete("1.0", "end")
        if lines:
            cleaned = [_clean_display_text(x) for x in lines if x and x.strip()]
            self.points_box.insert("end", "\n".join(f"• {x}" for x in cleaned))
        self.points_box.configure(state="disabled")

    def _speak_text(self, text: str, lang: str = "en", token=None):
        if not self.voice_replies_enabled or self._closing or not text:
            return
        cache_key = hashlib.md5(f"{lang}|{self.voice_rate}|{text}".encode("utf-8")).hexdigest()
        tmp = os.path.join(tempfile.gettempdir(), f"friday_tts_{token or 'sys'}_{os.getpid()}.mp3")
        try:
            mp3_bytes = self._tts_cache.get(cache_key)
            if mp3_bytes is None:
                asyncio.run(edge_tts.Communicate(text, self.hi_voice if lang == "hi" else self.en_voice, rate=f"{self.voice_rate:+d}%").save(tmp))
                with open(tmp, "rb") as f:
                    mp3_bytes = f.read()
                self._tts_cache[cache_key] = mp3_bytes
            else:
                with open(tmp, "wb") as f:
                    f.write(mp3_bytes)
            if self._closing or (token is not None and token != self._turn_token):
                return
            snd = pygame.mixer.Sound(tmp)
            self._audio_series = _estimate_audio_amp_series(snd)
            self._audio_duration = max(1.0, snd.get_length())
            self._audio_play_start = time.perf_counter()
            if token is not None:
                self.after(0, lambda: setattr(self, "mode", "SPEAKING"))
            if self.voice_channel:
                self.voice_channel.play(snd)
                while self.voice_channel.get_busy() and not self._closing and (token is None or token == self._turn_token):
                    pygame.time.Clock().tick(30)
        finally:
            self._audio_series = []
            try: os.remove(tmp)
            except OSError: pass

    def _process_turn(self, raw_msg: str, is_voice: bool, is_retry: bool):
        self._turn_token += 1
        token = self._turn_token
        t0 = time.perf_counter()
        try:
            msg = _normalize_voice_command(raw_msg, self.mistakes.get("stt_fixes"), self.stt_train.get("aliases"))
            if not is_retry:
                self._history.append(msg)
                self._history_idx = len(self._history)
                self.after(0, self._add_bubble, "user", msg)

            low = msg.lower().strip()
            reply, pts = None, None
            spoken_lang, spoken_text = "en", None

            m_fix = re.match(r"^(?:fix that|wrong|remember correction)[:\s]+(.+)$", msg, re.IGNORECASE)
            if m_fix:
                self._learn_mistake(m_fix.group(1), self._last_prompt, self._last_reply)
                reply, pts = f"Learned: {m_fix.group(1)}", [f"Rules: {len(self.mistakes['rules'])}"]

            elif low in ("shortcuts", "help"):
                self.after(0, self._open_shortcuts_modal)
                reply, pts = "Opened shortcuts.", ["F1: Shortcuts"]

            elif "mute" in low:
                reply = _set_volume_percent(mute="unmute" not in low)
                actual = _get_volume_percent()
                if actual is not None:
                    self.after(0, lambda v=actual: self._sync_level_controls(vol=v))
                pts = [reply]
            elif _parse_target_level(low, "volume") is not None:
                lvl = _parse_target_level(low, "volume")
                reply = _set_volume_percent(level=lvl)
                actual = _get_volume_percent()
                if actual is not None:
                    self.after(0, lambda v=actual: self._sync_level_controls(vol=v))
                pts = [reply]
            elif "volume" in low and any(k in low for k in ("up", "increase", "badhao")):
                reply = _set_volume_percent(delta=15)
                actual = _get_volume_percent()
                if actual is not None:
                    self.after(0, lambda v=actual: self._sync_level_controls(vol=v))
                pts = [reply]
            elif "volume" in low and any(k in low for k in ("down", "decrease", "kam")):
                reply = _set_volume_percent(delta=-15)
                actual = _get_volume_percent()
                if actual is not None:
                    self.after(0, lambda v=actual: self._sync_level_controls(vol=v))
                pts = [reply]

            elif _parse_target_level(low, "brightness") is not None:
                lvl = _parse_target_level(low, "brightness")
                reply = _set_brightness(level=lvl)
                actual = _get_brightness_percent()
                if actual is not None:
                    self.after(0, lambda v=actual: self._sync_level_controls(bri=v))
                pts = [reply]
            elif "brightness" in low and any(k in low for k in ("up", "increase", "badhao")):
                reply = _set_brightness(delta=20)
                actual = _get_brightness_percent()
                if actual is not None:
                    self.after(0, lambda v=actual: self._sync_level_controls(bri=v))
                pts = [reply]
            elif "brightness" in low and any(k in low for k in ("down", "decrease", "kam")):
                reply = _set_brightness(delta=-20)
                actual = _get_brightness_percent()
                if actual is not None:
                    self.after(0, lambda v=actual: self._sync_level_controls(bri=v))
                pts = [reply]

            elif EXPLICIT_MUSIC_RE.match(low):
                m_song = EXPLICIT_MUSIC_RE.match(low)
                song_q = (m_song.group(1) or m_song.group(2) or "").strip()
                reply, title = play_music_with_meta(song_q)
                pts = [f"Track: {title}"]
                self._track_label = f"AUDIO · {title[:26]}"

            elif OPEN_CMD_RE.match(low):
                target = OPEN_CMD_RE.match(low).group(1).strip()
                if target in SITE_SHORTCUTS or re.search(r"\.[a-z]{2,}", target) or low.startswith(("go to ", "visit ")):
                    reply = open_website(target)
                else:
                    reply = open_application(target)
                pts = [reply]

            elif CREATOR_QUERY_RE.search(msg):
                reply = CREATOR_ANSWER
                pts = ["Krishna Kumar Patel", "Sunbeam School, Ayodhya", "Class 11"]

            elif any(k in low for k in ("look at my screen", "read screen", "what is on my screen")) and ImageGrab is not None and self.client:
                tmp = os.path.join(tempfile.gettempdir(), f"friday_scr_{token}.png")
                open_wins = _list_open_windows()
                ev = threading.Event()
                self.after(0, lambda: (_capture_desktop_screenshot(tmp, hide_window=self), ev.set()))
                ev.wait(timeout=4.0)
                try:
                    with open(tmp, "rb") as f:
                        img_bytes = f.read()
                    resp = self.client.models.generate_content(
                        model=MODEL_ID,
                        contents=[types.Part.from_bytes(data=img_bytes, mime_type="image/png"), f"Open windows: {', '.join(open_wins[:10])}. Short 4-line reply (LANG, SPOKEN, CHAT_EN, POINTS): {msg}"],
                    )
                    spoken_lang, spoken_text, reply, pts = _parse_assistant_output(getattr(resp, "text", "") or "", msg)
                finally:
                    try: os.remove(tmp)
                    except OSError: pass
            else:
                if not self.chat:
                    raise RuntimeError(self._init_error or "Gemini not ready.")
                resp = self.chat.send_message(f"Brief 4-line reply (LANG, SPOKEN, CHAT_EN, POINTS):\n{msg}")
                spoken_lang, spoken_text, reply, pts = _parse_assistant_output(getattr(resp, "text", "") or "", msg)

            self._latency_ms = int((time.perf_counter() - t0) * 1000)
            self._last_prompt, self._last_reply = msg, reply
            self.after(0, lambda r=reply, p=pts, m=msg: (self._add_bubble("friday", r, retry_prompt=m), self._set_points(p or [])))
            self._speak_text(spoken_text or reply, spoken_lang, token=token)
        except Exception as exc:
            _log_debug(f"turn error: {exc}")
            if token == self._turn_token:
                self.after(0, self._add_bubble, "friday", f"Error: {exc}")
        finally:
            if token == self._turn_token:
                self.after(0, self._stop_all)

    def _persist(self):
        try:
            self.update_idletasks()
            if self.state() == "normal":
                self.prefs["window_pos"] = [self.winfo_x(), self.winfo_y()]
                self.prefs["window_size"] = [self.winfo_width(), self.winfo_height()]
        except Exception:
            pass
        self.prefs.update({
            "voice_enabled": self.voice_replies_enabled,
            "sound_fx_enabled": self.sound_fx_enabled,
            "always_on_top": self.always_on_top,
            "run_on_startup": self.run_on_startup,
            "hud_preset": self.hud_preset,
            "font_style": self.font_style_name,
            "stage_height": self.stage_height_key,
            "show_rings": self.show_rings,
            "show_wave": self.show_wave,
            "show_telemetry": self.show_telemetry,
        })
        _save_json(PREFS_PATH, self.prefs)

    def _on_close(self):
        self._closing = True
        self._stop_all()
        self._persist()
        try:
            if self._vol_job is not None:
                self.after_cancel(self._vol_job)
            if self._bri_job is not None:
                self.after_cancel(self._bri_job)
            self.loopback.close()
            if self._tray_icon:
                self._tray_icon.stop()
            pygame.mixer.quit()
            if self.client:
                self.client.close()
        finally:
            self.destroy()


if __name__ == "__main__":
    _set_windows_app_id()
    FridayApp().mainloop()
