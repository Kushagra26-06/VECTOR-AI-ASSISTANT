import sqlite3
from datetime import datetime, timezone
from typing import Dict, List
from backend.config import DATA_DIR

DB_PATH = DATA_DIR / "assistant.db"


def _get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_tasks_db() -> None:
    with _get_conn() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                category TEXT DEFAULT 'todo',
                due_at TEXT DEFAULT '',
                status TEXT DEFAULT 'pending',
                notes TEXT DEFAULT '',
                created_at TEXT NOT NULL
            )
            """
        )


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def add_task(title: str, category: str = "todo", due_at: str = "", notes: str = "") -> Dict:
    with _get_conn() as conn:
        cur = conn.execute(
            "INSERT INTO tasks (title, category, due_at, status, notes, created_at) VALUES (?, ?, ?, 'pending', ?, ?)",
            (title, category, due_at, notes, _now()),
        )
        return {"id": cur.lastrowid, "title": title, "category": category, "due_at": due_at, "status": "pending"}


def list_tasks(status: str = "pending", category: str = "") -> List[Dict]:
    with _get_conn() as conn:
        query = "SELECT id, title, category, due_at, status, notes, created_at FROM tasks WHERE 1=1"
        params: List[str] = []
        if status:
            query += " AND status = ?"
            params.append(status)
        if category:
            query += " AND category = ?"
            params.append(category)
        query += " ORDER BY id DESC"
        rows = conn.execute(query, params).fetchall()
        return [dict(r) for r in rows]


def complete_task(task_id: int) -> bool:
    with _get_conn() as conn:
        cur = conn.execute("UPDATE tasks SET status = 'done' WHERE id = ?", (task_id,))
        return cur.rowcount > 0


def delete_task(task_id: int) -> bool:
    with _get_conn() as conn:
        cur = conn.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
        return cur.rowcount > 0


init_tasks_db()
