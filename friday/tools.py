import os
import re
import shutil
import subprocess
import threading
import webbrowser
from difflib import SequenceMatcher
from pathlib import Path
from urllib.parse import urlparse

try:
    import pyperclip
except Exception:
    pyperclip = None

APP_ALIASES = {
    "notepad": ["notepad.exe"],
    "calculator": ["calc.exe"],
    "calc": ["calc.exe"],
    "explorer": ["explorer.exe"],
    "file explorer": ["explorer.exe"],
    "vscode": ["code"],
    "vs code": ["code"],
    "code": ["code"],
    "chrome": ["chrome"],
    "browser": ["chrome"],
    "cmd": ["cmd.exe"],
    "terminal": ["wt.exe", "cmd.exe"],
}

SITE_SHORTCUTS = {
    "youtube": "https://www.youtube.com",
    "yt": "https://www.youtube.com",
    "github": "https://github.com",
    "google": "https://www.google.com",
    "chatgpt": "https://chatgpt.com",
    "whatsapp": "https://web.whatsapp.com",
    "gmail": "https://mail.google.com",
    "reddit": "https://www.reddit.com",
    "stack overflow": "https://stackoverflow.com",
}

CHROME_PATHS = [
    Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
    Path(r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"),
    Path.home() / r"AppData\Local\Google\Chrome\Application\chrome.exe",
]

_ACTIVE_TIMERS: list[threading.Timer] = []


def _score(a: str, b: str) -> float:
    return SequenceMatcher(None, a.lower(), b.lower()).ratio()


def _find_chrome() -> str | None:
    for p in CHROME_PATHS:
        if p.exists():
            return str(p)
    return shutil.which("chrome") or shutil.which("google-chrome")


def open_website_in_chrome(url_or_name: str, memory=None) -> str:
    """Open any website URL or common site name specifically in Google Chrome."""
    raw = url_or_name.strip()
    raw = re.sub(r"^(open|kholo|chalaao|chalao|chrome mein|in chrome)\s+", "", raw, flags=re.I).strip()
    key = raw.lower()

    if key in SITE_SHORTCUTS:
        cleaned = SITE_SHORTCUTS[key]
    elif "." not in raw and " " not in raw:
        cleaned = f"https://www.{key}.com"
    else:
        cleaned = raw if re.match(r"^https?://", raw, flags=re.I) else f"https://{raw}"

    parsed = urlparse(cleaned)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        return f"Blocked unsafe URL: {url_or_name}"

    chrome_exe = _find_chrome()
    try:
        if chrome_exe:
            subprocess.Popen([chrome_exe, cleaned], shell=False)
            via = "Google Chrome"
        else:
            webbrowser.open(cleaned)
            via = "default browser (Chrome not found)"
        if memory:
            memory.record_open("chrome_url", cleaned)
        return f"Opened {cleaned} in {via}."
    except Exception as exc:
        return f"Failed to open {cleaned} in Chrome: {exc}"


def discover_candidates(query: str, max_results: int = 5) -> dict:
    """Inspect what app, website, or local file the user likely wants to open."""
    q = query.strip().lower()
    matches = []

    for alias in APP_ALIASES:
        ratio = _score(q, alias)
        if q in alias or alias in q or ratio >= 0.55:
            matches.append({"type": "app", "name": alias, "score": round(ratio + 0.25, 2)})

    for name, url in SITE_SHORTCUTS.items():
        ratio = _score(q, name)
        if q in name or name in q or ratio >= 0.55:
            matches.append({"type": "website", "name": name, "target": url, "score": round(ratio + 0.2, 2)})

    roots = [Path.home() / "Desktop", Path.home() / "Documents", Path.home() / "Downloads"]
    exts = {".py", ".html", ".css", ".js", ".pdf", ".txt", ".md", ".docx", ".pptx", ".lnk"}
    for root in roots:
        if not root.exists():
            continue
        for item in root.rglob("*"):
            if item.is_file() and item.suffix.lower() in exts:
                ratio = _score(q, item.stem)
                if q in item.stem.lower() or ratio >= 0.65:
                    matches.append({
                        "type": "file",
                        "name": item.name,
                        "target": str(item),
                        "score": round(ratio, 2),
                    })
                    if len(matches) >= 30:
                        break

    matches.sort(key=lambda m: m["score"], reverse=True)
    return {"query": query, "candidates": matches[:max_results]}


def open_app(app_or_query: str, memory=None) -> str:
    """Launch an allowlisted app, Chrome site shortcut, or surface closest matches."""
    key = app_or_query.strip().lower()
    if key in SITE_SHORTCUTS:
        return open_website_in_chrome(SITE_SHORTCUTS[key], memory=memory)

    cmd_list = APP_ALIASES.get(key)
    if not cmd_list:
        found = discover_candidates(key, max_results=3)["candidates"]
        if found:
            top = found[0]
            if top["type"] == "website":
                return open_website_in_chrome(top["target"], memory=memory)
            if top["type"] == "app":
                cmd_list = APP_ALIASES[top["name"]]
                key = top["name"]
            else:
                options = ", ".join(f"{c['name']} ({c['type']})" for c in found)
                return f"Did not auto-launch '{app_or_query}'. Closest matches: {options}"
        else:
            return f"Could not identify '{app_or_query}'. Known apps: {', '.join(sorted(APP_ALIASES))}"

    for cmd in cmd_list:
        try:
            subprocess.Popen([cmd] if os.name == "nt" else [cmd], shell=False)
            if memory:
                memory.record_open("app", key)
            return f"Launched {key}."
        except OSError:
            continue
    return f"Failed to launch {key}."


def read_clipboard(max_chars: int = 2000) -> str:
    """Read current clipboard text for code/error/note explanation."""
    if pyperclip is None:
        return "Clipboard helper unavailable (install pyperclip)."
    try:
        text = pyperclip.paste() or ""
        text = text.strip()
        if not text:
            return "Clipboard is empty."
        return text[:max_chars]
    except Exception as exc:
        return f"Could not read clipboard: {exc}"


def set_timer(seconds: int, label: str = "Timer", on_done=None) -> str:
    """Start a background timer in seconds."""
    secs = max(1, min(int(seconds), 86400))

    def _fire():
        if callable(on_done):
            on_done(f"Time up: {label}")

    t = threading.Timer(secs, _fire)
    t.daemon = True
    t.start()
    _ACTIVE_TIMERS.append(t)
    return f"Timer set for {secs} seconds ({label})."
