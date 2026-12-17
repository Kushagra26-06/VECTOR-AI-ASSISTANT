import sqlite3
from datetime import datetime, timezone
from typing import Dict, List
from backend.config import DATA_DIR

DB_PATH = DATA_DIR / "assistant.db"


def _get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with _get_conn() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS preferences (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS projects (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT UNIQUE NOT NULL,
                description TEXT DEFAULT '',
                status TEXT DEFAULT 'active',
                updated_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS conversations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT NOT NULL,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS sessions (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                pinned INTEGER DEFAULT 0,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )
        cols = [r["name"] for r in conn.execute("PRAGMA table_info(sessions)").fetchall()]
        if "pinned" not in cols:
            conn.execute("ALTER TABLE sessions ADD COLUMN pinned INTEGER DEFAULT 0")


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def set_preference(key: str, value: str) -> None:
    with _get_conn() as conn:
        conn.execute(
            """
            INSERT INTO preferences (key, value, updated_at)
            VALUES (?, ?, ?)
            ON CONFLICT(key) DO UPDATE SET value=excluded.value, updated_at=excluded.updated_at
            """,
            (key, value, _now()),
        )


def get_preferences() -> Dict[str, str]:
    with _get_conn() as conn:
        rows = conn.execute("SELECT key, value FROM preferences").fetchall()
        return {row["key"]: row["value"] for row in rows}


def upsert_project(name: str, description: str = "", status: str = "active") -> None:
    with _get_conn() as conn:
        conn.execute(
            """
            INSERT INTO projects (name, description, status, updated_at)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(name) DO UPDATE SET
                description=excluded.description,
                status=excluded.status,
                updated_at=excluded.updated_at
            """,
            (name, description, status, _now()),
        )


def get_projects() -> List[Dict[str, str]]:
    with _get_conn() as conn:
        rows = conn.execute(
            "SELECT name, description, status, updated_at FROM projects ORDER BY updated_at DESC"
        ).fetchall()
        return [dict(row) for row in rows]


def save_message(session_id: str, role: str, content: str) -> None:
    now = _now()
    with _get_conn() as conn:
        existing = conn.execute("SELECT id FROM sessions WHERE id = ?", (session_id,)).fetchone()
        if not existing:
            title = (content[:42] + "...") if len(content) > 42 else content
            conn.execute(
                "INSERT INTO sessions (id, title, created_at, updated_at) VALUES (?, ?, ?, ?)",
                (session_id, title or "New Chat", now, now),
            )
        else:
            conn.execute("UPDATE sessions SET updated_at = ? WHERE id = ?", (now, session_id))
        conn.execute(
            "INSERT INTO conversations (session_id, role, content, created_at) VALUES (?, ?, ?, ?)",
            (session_id, role, content, now),
        )


def list_sessions() -> List[Dict[str, str]]:
    with _get_conn() as conn:
        rows = conn.execute(
            "SELECT id, title, pinned, created_at, updated_at FROM sessions ORDER BY pinned DESC, updated_at DESC"
        ).fetchall()
        return [dict(row) for row in rows]


def pin_session(session_id: str, pinned: bool) -> None:
    with _get_conn() as conn:
        conn.execute(
            "UPDATE sessions SET pinned = ? WHERE id = ?",
            (1 if pinned else 0, session_id),
        )


def delete_session(session_id: str) -> None:
    with _get_conn() as conn:
        conn.execute("DELETE FROM conversations WHERE session_id = ?", (session_id,))
        conn.execute("DELETE FROM sessions WHERE id = ?", (session_id,))


def rename_session(session_id: str, title: str) -> None:
    with _get_conn() as conn:
        conn.execute(
            "UPDATE sessions SET title = ?, updated_at = ? WHERE id = ?",
            (title, _now(), session_id),
        )


def get_session_messages(session_id: str) -> List[Dict[str, str]]:
    with _get_conn() as conn:
        rows = conn.execute(
            "SELECT role, content, created_at FROM conversations WHERE session_id = ? ORDER BY id ASC",
            (session_id,),
        ).fetchall()
        return [dict(row) for row in rows]


def search_memory(query: str, limit: int = 5) -> List[Dict[str, str]]:
    words = [w.strip() for w in query.split() if len(w.strip()) > 2]
    with _get_conn() as conn:
        if not words:
            rows = conn.execute(
                "SELECT session_id, role, content, created_at FROM conversations ORDER BY id DESC LIMIT ?",
                (limit,),
            ).fetchall()
            return [dict(row) for row in rows]

        clauses = " OR ".join(["content LIKE ?" for _ in words])
        params = [f"%{w}%" for w in words] + [limit]
        rows = conn.execute(
            f"SELECT session_id, role, content, created_at FROM conversations WHERE {clauses} ORDER BY id DESC LIMIT ?",
            params,
        ).fetchall()
        return [dict(row) for row in rows]


def build_memory_context(query: str) -> str:
    parts: List[str] = []
    prefs = get_preferences()
    if prefs:
        pref_lines = [f"- {k}: {v}" for k, v in prefs.items()]
        parts.append("User Preferences:\n" + "\n".join(pref_lines))

    projects = get_projects()
    if projects:
        proj_lines = [f"- {p['name']} ({p['status']}): {p['description']}" for p in projects[:5]]
        parts.append("Ongoing Projects:\n" + "\n".join(proj_lines))

    past = search_memory(query, limit=4)
    if past:
        past_lines = [f"- [{m['role']}] {m['content'][:200]}" for m in past]
        parts.append("Relevant Past Messages:\n" + "\n".join(past_lines))

    return "\n\n".join(parts)


init_db()
