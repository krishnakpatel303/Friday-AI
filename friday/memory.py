import json
import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent / "friday_memory.db"

DEFAULT_GUI_SETTINGS = {
    "accent": "#38bdf8",
    "accent_2": "#818cf8",
    "bg_top": "#152544",
    "orb_size": 132,
    "font_scale": 1.0,
    "glass_blur": 12,
    "default_mode": "voice_only",
    "default_lang": "hinglish",
    "speak_in_chat": False,
    "pause_memory": False,
}


class MemoryStore:
    def __init__(self, db_path: Path = DB_PATH):
        self.conn = sqlite3.connect(db_path, check_same_thread=False)
        self._init_tables()

    def _init_tables(self):
        with self.conn:
            self.conn.execute(
                """
                CREATE TABLE IF NOT EXISTS messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    role TEXT NOT NULL,
                    mode TEXT NOT NULL,
                    content TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
                """
            )
            self.conn.execute(
                """
                CREATE TABLE IF NOT EXISTS facts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    key TEXT UNIQUE NOT NULL,
                    value TEXT NOT NULL,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
                """
            )
            self.conn.execute(
                """
                CREATE TABLE IF NOT EXISTS opened_targets (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    kind TEXT NOT NULL,
                    target TEXT NOT NULL,
                    opened_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
                """
            )
            self.conn.execute(
                """
                CREATE TABLE IF NOT EXISTS gui_settings (
                    id INTEGER PRIMARY KEY CHECK (id = 1),
                    settings_json TEXT NOT NULL
                )
                """
            )
            existing = self.conn.execute("SELECT id FROM gui_settings WHERE id = 1").fetchone()
            if not existing:
                self.conn.execute(
                    "INSERT INTO gui_settings (id, settings_json) VALUES (1, ?)",
                    (json.dumps(DEFAULT_GUI_SETTINGS),),
                )

    def get_gui_settings(self) -> dict:
        row = self.conn.execute("SELECT settings_json FROM gui_settings WHERE id = 1").fetchone()
        merged = dict(DEFAULT_GUI_SETTINGS)
        if row:
            try:
                merged.update(json.loads(row[0]))
            except json.JSONDecodeError:
                pass
        return merged

    def save_gui_settings(self, partial: dict) -> dict:
        current = self.get_gui_settings()
        for k, v in partial.items():
            if k in DEFAULT_GUI_SETTINGS:
                current[k] = v
        with self.conn:
            self.conn.execute(
                "UPDATE gui_settings SET settings_json = ? WHERE id = 1",
                (json.dumps(current),),
            )
        return current

    def add_message(self, role: str, content: str, mode: str = "chat"):
        if self.get_gui_settings().get("pause_memory"):
            return
        with self.conn:
            self.conn.execute(
                "INSERT INTO messages (role, mode, content) VALUES (?, ?, ?)",
                (role, mode, content),
            )

    def recent_messages(self, limit: int = 12) -> list[dict]:
        rows = self.conn.execute(
            "SELECT role, content FROM messages ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
        return [{"role": r[0], "content": r[1]} for r in reversed(rows)]

    def set_fact(self, key: str, value: str):
        if self.get_gui_settings().get("pause_memory"):
            return
        with self.conn:
            self.conn.execute(
                """
                INSERT INTO facts (key, value) VALUES (?, ?)
                ON CONFLICT(key) DO UPDATE SET value=excluded.value, updated_at=CURRENT_TIMESTAMP
                """,
                (key.strip().lower(), value.strip()),
            )

    def forget_fact(self, key_or_query: str) -> int:
        q = f"%{key_or_query.strip().lower()}%"
        with self.conn:
            cur = self.conn.execute(
                "DELETE FROM facts WHERE lower(key) LIKE ? OR lower(value) LIKE ?",
                (q, q),
            )
            return cur.rowcount

    def list_facts(self) -> list[dict]:
        rows = self.conn.execute("SELECT key, value FROM facts ORDER BY key").fetchall()
        return [{"key": r[0], "value": r[1]} for r in rows]

    def get_facts_summary(self) -> str:
        facts = self.list_facts()
        if not facts:
            return "No saved facts yet."
        return "; ".join(f"{f['key']}: {f['value']}" for f in facts)

    def record_open(self, kind: str, target: str):
        if self.get_gui_settings().get("pause_memory"):
            return
        with self.conn:
            self.conn.execute(
                "INSERT INTO opened_targets (kind, target) VALUES (?, ?)",
                (kind, target),
            )

    def recent_targets(self, limit: int = 6) -> list[str]:
        rows = self.conn.execute(
            "SELECT kind, target FROM opened_targets ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
        return [f"{k}: {t}" for k, t in rows]
