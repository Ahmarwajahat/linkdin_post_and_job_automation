import json
import os
from datetime import datetime
import psycopg2
from psycopg2.extras import RealDictCursor
from dotenv import load_dotenv

load_dotenv()

def get_past_topics(limit: int = 50) -> list[str]:
    """Neon DB se pichle saare scheduled/published topics nikalta hai taake repeat na hon."""
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT topic FROM scheduled_posts ORDER BY id DESC LIMIT %s;",
                (limit,),
            )
            return [r["topic"] for r in cur.fetchall()]

def get_conn():
    db_url = os.getenv("DATABASE_URL")
    if not db_url:
        raise ValueError("DATABASE_URL .env mein missing hai.")
    return psycopg2.connect(db_url, cursor_factory=RealDictCursor)


def init_cloud_db():
    """Neon PostgreSQL mein required tables aur default settings create karta hai."""
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                CREATE TABLE IF NOT EXISTS scheduled_posts (
                    id SERIAL PRIMARY KEY,
                    topic TEXT NOT NULL,
                    post_text TEXT NOT NULL,
                    visual_urls JSONB DEFAULT '[]'::jsonb,
                    scheduled_time TIMESTAMP NOT NULL,
                    status TEXT DEFAULT 'PENDING',
                    created_at TIMESTAMP DEFAULT NOW()
                );
            """)
            cur.execute("""
                CREATE TABLE IF NOT EXISTS app_settings (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL
                );
            """)
            cur.execute("""
                CREATE TABLE IF NOT EXISTS user_profiles (
                    id TEXT PRIMARY KEY,
                    profile_json JSONB NOT NULL,
                    updated_at TIMESTAMP DEFAULT NOW()
                );
            """)
            cur.execute("""
                CREATE TABLE IF NOT EXISTS applications (
                    id SERIAL PRIMARY KEY,
                    role_title TEXT NOT NULL,
                    opportunity_type TEXT DEFAULT 'Job',
                    recruiter_email TEXT,
                    subject TEXT,
                    status TEXT DEFAULT 'APPLIED',
                    applied_at TIMESTAMP DEFAULT NOW(),
                    last_followup_at TIMESTAMP
                );
            """)

            # Default settings insert karein agar pehle se na hon
            cur.execute("""
                INSERT INTO app_settings (key, value)
                VALUES ('default_post_time', '18:00'), ('auto_publish_enabled', 'true')
                ON CONFLICT (key) DO NOTHING;
            """)
        conn.commit()


def get_setting(key: str, default: str = "") -> str:
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT value FROM app_settings WHERE key = %s", (key,))
            row = cur.fetchone()
            return row["value"] if row else default


def set_setting(key: str, value: str):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                INSERT INTO app_settings (key, value)
                VALUES (%s, %s)
                ON CONFLICT (key) DO UPDATE SET value = EXCLUDED.value;
            """, (key, str(value)))
        conn.commit()
def has_post_for_today() -> bool:
    """Check karta hai ke aaj ki date ke liye koi post already scheduled ya published hai ya nahi."""
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT 1 FROM scheduled_posts
                WHERE DATE(scheduled_time) = CURRENT_DATE
                LIMIT 1;
                """
            )
            return cur.fetchone() is not None
def log_application(role_title: str, opportunity_type: str, recruiter_email: str, subject: str) -> int:
    init_cloud_db()
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO applications (role_title, opportunity_type, recruiter_email, subject, status)
                VALUES (%s, %s, %s, %s, 'APPLIED')
                RETURNING id;
                """,
                (role_title, opportunity_type, recruiter_email, subject),
            )
            app_id = cur.fetchone()["id"]
        conn.commit()
    return app_id


def list_applications() -> list[dict]:
    init_cloud_db()
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM applications ORDER BY applied_at DESC;")
            return cur.fetchall()


def update_application_status(app_id: int, status: str):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("UPDATE applications SET status = %s WHERE id = %s;", (status, app_id))
        conn.commit()


def mark_followup_sent(app_id: int):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "UPDATE applications SET last_followup_at = NOW(), status = 'FOLLOWED_UP' WHERE id = %s;",
                (app_id,),
            )
        conn.commit()

