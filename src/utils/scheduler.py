import json
from datetime import datetime
from apscheduler.schedulers.background import BackgroundScheduler
from src.db.cloud_db import get_conn, init_cloud_db, get_setting, set_setting

_SCHEDULER = None


def get_default_post_time() -> str:
    init_cloud_db()
    return get_setting("default_post_time", "18:00")


def set_default_post_time(time_str: str):
    """HH:MM format mein default daily time save karta hai."""
    init_cloud_db()
    set_setting("default_post_time", time_str)


def is_auto_publish_enabled() -> bool:
    init_cloud_db()
    return get_setting("auto_publish_enabled", "true").lower() == "true"


def set_auto_publish_enabled(enabled: bool):
    init_cloud_db()
    set_setting("auto_publish_enabled", "true" if enabled else "false")


def schedule_linkedin_post(topic: str, post_text: str, visual_urls: list[str], run_at: datetime) -> int:
    """Post ko Neon DB mein save karta hai aur background scheduler active karta hai."""
    init_cloud_db()
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO scheduled_posts (topic, post_text, visual_urls, scheduled_time, status)
                VALUES (%s, %s, %s::jsonb, %s, 'PENDING')
                RETURNING id;
                """,
                (topic, post_text, json.dumps(visual_urls), run_at),
            )
            post_id = cur.fetchone()["id"]
        conn.commit()
    get_scheduler()  # Ensure background poller is running
    return post_id


def update_post_schedule_time(post_id: int, new_run_at: datetime):
    """Kisi bhi individual post ka time override karne ke liye."""
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "UPDATE scheduled_posts SET scheduled_time = %s, status = 'PENDING' WHERE id = %s;",
                (new_run_at, post_id),
            )
        conn.commit()


def _publish_job(post_id: int, force: bool = False):
    """Single post ko LinkedIn par publish karta hai. force=True manual 'Publish Now' ke liye."""
    from src.mcp_servers.linkedin_mcp import publish_linkedin_post

    if not force and not is_auto_publish_enabled():
        return

    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT post_text, visual_urls FROM scheduled_posts WHERE id = %s;",
                (post_id,),
            )
            row = cur.fetchone()
            if not row:
                return
            post_text = row["post_text"]
            visual_urls = row["visual_urls"] or []
            try:
                publish_linkedin_post(post_text, image_paths=visual_urls)
                cur.execute("UPDATE scheduled_posts SET status = 'PUBLISHED' WHERE id = %s;", (post_id,))
            except Exception as e:
                cur.execute("UPDATE scheduled_posts SET status = %s WHERE id = %s;", (f"FAILED: {e}", post_id))
        conn.commit()


def publish_due_posts() -> int:
    """Neon DB se wo saari PENDING posts publish karta hai jinka time aa chuka hai."""
    init_cloud_db()
    if not is_auto_publish_enabled():
        return 0

    now = datetime.now()
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT id FROM scheduled_posts
                WHERE status = 'PENDING' AND scheduled_time <= %s
                ORDER BY scheduled_time ASC;
                """,
                (now,),
            )
            due_ids = [r["id"] for r in cur.fetchall()]

    for pid in due_ids:
        _publish_job(pid, force=False)
    return len(due_ids)


def list_scheduled_posts() -> list[dict]:
    init_cloud_db()
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT id, topic, scheduled_time, status, visual_urls
                FROM scheduled_posts
                ORDER BY scheduled_time ASC;
                """
            )
            rows = cur.fetchall()
    return [
        {
            "id": r["id"],
            "topic": r["topic"],
            "scheduled_time": r["scheduled_time"].isoformat() if hasattr(r["scheduled_time"], "isoformat") else str(r["scheduled_time"]),
            "status": r["status"],
            "visual_paths": r["visual_urls"] or [],
        }
        for r in rows
    ]


def get_scheduler() -> BackgroundScheduler:
    """Har 60 seconds baad Neon DB check karke due posts auto-publish karta hai."""
    global _SCHEDULER
    if _SCHEDULER is None:
        init_cloud_db()
        _SCHEDULER = BackgroundScheduler()
        _SCHEDULER.add_job(publish_due_posts, "interval", seconds=60, id="cloud_poller", replace_existing=True)
        _SCHEDULER.start()
    return _SCHEDULER
