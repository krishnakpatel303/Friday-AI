import threading
from pathlib import Path
import webview
from PIL import Image, ImageDraw
import pystray

from brain import FridayBrain
from memory import MemoryStore
from voice import listen_once, speak_text, stop_speaking

UI_PATH = Path(__file__).parent / "ui" / "index.html"


class FridayAPI:
    def __init__(self, brain: FridayBrain, memory: MemoryStore):
        self.brain = brain
        self.memory = memory

    def get_gui_settings(self) -> dict:
        return self.memory.get_gui_settings()

    def save_gui_settings(self, partial: dict) -> dict:
        return self.memory.save_gui_settings(partial)

    def get_facts(self) -> list[dict]:
        return self.memory.list_facts()

    def forget_fact(self, key: str) -> int:
        return self.memory.forget_fact(key)

    def stop_voice(self):
        stop_speaking()

    def send_message(self, text: str, mode: str = "chat", lang: str = "hinglish") -> dict:
        result = self.brain.ask(text, mode=mode, lang_pref=lang)
        settings = self.memory.get_gui_settings()
        if mode == "voice_only" or settings.get("speak_in_chat"):
            threading.Thread(target=speak_text, args=(result["reply"],), daemon=True).start()
        return result

    def voice_command(self, mode: str = "voice_only", lang: str = "hinglish") -> dict:
        stop_speaking()
        try:
            transcript = listen_once(lang_pref=lang)
        except Exception as exc:
            return {"transcript": "", "reply": f"Mic error: {exc}", "actions": []}

        result = self.brain.ask(transcript, mode=mode, lang_pref=lang)
        threading.Thread(target=speak_text, args=(result["reply"],), daemon=True).start()
        return {
            "transcript": transcript,
            "reply": result["reply"],
            "actions": result["actions"],
        }


def _make_tray_icon() -> Image.Image:
    img = Image.new("RGBA", (64, 64), (7, 11, 20, 255))
    draw = ImageDraw.Draw(img)
    draw.ellipse((10, 10, 54, 54), fill=(56, 189, 248, 255))
    return img


def main():
    memory = MemoryStore()
    memory.set_fact("assistant_name", "FRIDAY")
    memory.set_fact("languages", "English, Hindi, Hinglish")

    def on_timer_done(msg: str):
        memory.add_message("assistant", msg, mode="voice_only")
        threading.Thread(target=speak_text, args=(msg,), daemon=True).start()

    brain = FridayBrain(memory=memory, on_timer_done=on_timer_done)
    api = FridayAPI(brain=brain, memory=memory)

    window = webview.create_window(
        title="FRIDAY",
        url=UI_PATH.as_uri(),
        js_api=api,
        width=560,
        height=740,
        resizable=True,
    )

    def show_window(icon=None, item=None):
        window.show()

    def quit_app(icon, item):
        stop_speaking()
        icon.stop()
        window.destroy()

    def run_tray():
        menu = pystray.Menu(
            pystray.MenuItem("Open FRIDAY", show_window, default=True),
            pystray.MenuItem("Stop Voice", lambda icon, item: stop_speaking()),
            pystray.MenuItem("Quit", quit_app),
        )
        tray = pystray.Icon("FRIDAY", _make_tray_icon(), "FRIDAY AI", menu)
        tray.run()

    threading.Thread(target=run_tray, daemon=True).start()
    webview.start()


if __name__ == "__main__":
    main()
