import hashlib
import sqlite3
from pathlib import Path

DB_PATH = Path("data/agent_memory.db")


def init_db():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS processed_posts (
                post_hash TEXT PRIMARY KEY,
                category TEXT,
                content_preview TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)


def get_post_hash(text: str) -> str:
    return hashlib.sha256(text.strip().encode("utf-8")).hexdigest()


def is_duplicate(text: str) -> bool:
    init_db()
    post_hash = get_post_hash(text)
    with sqlite3.connect(DB_PATH) as conn:
        row = conn.execute(
            "SELECT 1 FROM processed_posts WHERE post_hash = ?", (post_hash,)
        ).fetchone()
        return row is not None


def log_post(text: str, category: str):
    init_db()
    post_hash = get_post_hash(text)
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            "INSERT OR IGNORE INTO processed_posts (post_hash, category, content_preview) VALUES (?, ?, ?)",
            (post_hash, category, text[:120]),
        )
