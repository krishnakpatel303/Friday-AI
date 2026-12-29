import os
from dotenv import load_dotenv
from google import genai
from google.genai import types

from memory import MemoryStore
from tools import (
    discover_candidates,
    open_app,
    open_website_in_chrome,
    read_clipboard,
    set_timer,
)

load_dotenv()


class FridayBrain:
    def __init__(self, memory: MemoryStore, model: str = "gemini-3.5-flash-lite", on_timer_done=None):
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            raise RuntimeError("GEMINI_API_KEY missing in .env")
        self.client = genai.Client(api_key=api_key)
        self.model = model
        self.memory = memory
        self.on_timer_done = on_timer_done

    def _tool_declarations(self):
        mem = self.memory
        timer_cb = self.on_timer_done

        def open_in_chrome(url_or_name: str) -> str:
            """Open any website URL or site name in Google Chrome."""
            return open_website_in_chrome(url_or_name, memory=mem)

        def inspect_open_target(query: str) -> str:
            """Discover what app, website, or local file the user wants to open."""
            return str(discover_candidates(query))

        def launch_app(name: str) -> str:
            """Open an allowlisted desktop app or resolve closest match."""
            return open_app(name, memory=mem)

        def get_clipboard_text() -> str:
            """Read text currently copied to the clipboard (errors, code, notes)."""
            return read_clipboard()

        def start_timer(seconds: int, label: str = "FRIDAY Timer") -> str:
            """Start a countdown timer in seconds."""
            return set_timer(seconds=seconds, label=label, on_done=timer_cb)

        def remember_fact(key: str, value: str) -> str:
            """Save a durable user preference or fact to SQLite memory."""
            mem.set_fact(key, value)
            return f"Saved {key}: {value}"

        def forget_memory(query: str) -> str:
            """Delete saved memory facts matching the query."""
            removed = mem.forget_fact(query)
            return f"Removed {removed} memory item(s) matching '{query}'."

        return [
            open_in_chrome,
            inspect_open_target,
            launch_app,
            get_clipboard_text,
            start_timer,
            remember_fact,
            forget_memory,
        ]

    def _build_contents(self, user_text: str) -> list[types.Content]:
        history = self.memory.recent_messages(limit=12)
        contents: list[types.Content] = []
        for item in history:
            role = "user" if item["role"] == "user" else "model"
            contents.append(
                types.Content(role=role, parts=[types.Part.from_text(text=item["content"])])
            )
        contents.append(
            types.Content(role="user", parts=[types.Part.from_text(text=user_text)])
        )
        return contents

    def ask(self, user_text: str, mode: str = "chat", lang_pref: str = "hinglish") -> dict:
        facts = self.memory.get_facts_summary()
        recent_opens = ", ".join(self.memory.recent_targets()) or "none"

        lang_rule = {
            "hinglish": "Understand English, Hindi (Devanagari), and Hinglish naturally; reply in crisp, natural Hinglish or matching user tone.",
            "hi-IN": "Understand English, Hindi, and Hinglish; reply primarily in natural Hindi.",
            "en-IN": "Understand English, Hindi, and Hinglish; reply in clear English.",
        }.get(lang_pref, "Match the user's English, Hindi, or Hinglish naturally.")

        style_rule = (
            "Keep replies to 1-3 short spoken sentences. No markdown tables, no raw URLs, no code blocks."
            if mode == "voice_only"
            else "Use clean Markdown with brief action confirmations."
        )

        system_instruction = (
            "You are FRIDAY, Krishna's personal desktop AI assistant. "
            "Whenever the user asks to open any website (in English, Hindi, or Hinglish like 'kholo' or 'chalaao'), call open_in_chrome. "
            "Before opening an unfamiliar app or file, call inspect_open_target. "
            f"{lang_rule} {style_rule} "
            f"Saved memory: {facts}. Recently opened: {recent_opens}."
        )

        tools = self._tool_declarations()
        tool_map = {fn.__name__: fn for fn in tools}
        config = types.GenerateContentConfig(
            system_instruction=system_instruction,
            tools=tools,
            temperature=0.45,
        )

        response = self.client.models.generate_content(
            model=self.model,
            contents=self._build_contents(user_text),
            config=config,
        )

        actions_taken = []
        if response.function_calls:
            tool_parts = []
            for call in response.function_calls:
                fn = tool_map.get(call.name)
                args = dict(call.args or {})
                try:
                    result = fn(**args) if fn else f"Unknown tool: {call.name}"
                except Exception as exc:
                    result = f"Tool error ({call.name}): {exc}"
                actions_taken.append(f"{call.name}: {result}")
                tool_parts.append(
                    types.Part.from_function_response(
                        name=call.name,
                        response={"result": str(result)},
                    )
                )

            followup = self._build_contents(user_text) + [
                response.candidates[0].content,
                types.Content(role="tool", parts=tool_parts),
            ]
            response = self.client.models.generate_content(
                model=self.model,
                contents=followup,
                config=types.GenerateContentConfig(
                    system_instruction=system_instruction,
                    temperature=0.4,
                ),
            )

        reply_text = (response.text or "Done.").strip()
        self.memory.add_message("user", user_text, mode=mode)
        self.memory.add_message("assistant", reply_text, mode=mode)
        return {"reply": reply_text, "actions": actions_taken}
