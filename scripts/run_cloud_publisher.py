from datetime import datetime
from src.agents.weekly_content import generate_fresh_daily_post
from src.db.cloud_db import has_post_for_today, init_cloud_db
from src.utils.scheduler import (
    _publish_job,
    get_default_post_time,
    is_auto_publish_enabled,
    publish_due_posts,
    schedule_linkedin_post,
)


def run_daily_cloud_engine(max_slides: int = 5):
    init_cloud_db()
    if not is_auto_publish_enabled():
        print("Auto-Publish is PAUSED in Neon DB. Skipping.")
        return

    # 1. Pehle koi bhi scheduled due post publish karein
    published_count = publish_due_posts()
    print(f"Published {published_count} due scheduled post(s).")

    # 2. Agar aaj ki koi post nahi hai aur default time aa chuka hai -> khud fresh post banayein
    if not has_post_for_today():
        def_time_str = get_default_post_time()  # e.g., "18:00"
        h, m = map(int, def_time_str.split(":"))
        now = datetime.now()
        target_today = now.replace(hour=h, minute=m, second=0, microsecond=0)

        if now >= target_today:
            print("Aaj koi scheduled post nahi mili. Generating fresh daily post...")
            post_data = generate_fresh_daily_post(max_slides=max_slides)
            post_id = schedule_linkedin_post(
                topic=post_data["topic"],
                post_text=post_data["post_text"],
                visual_urls=post_data["visual_paths"],
                run_at=now,
            )
            _publish_job(post_id, force=False)
            print(f"Auto-generated & published fresh post (ID: {post_id}, Visuals: {len(post_data['visual_paths'])})!")
        else:
            print(f"Aaj ki auto-post {def_time_str} par trigger hogi.")


if __name__ == "__main__":
    run_daily_cloud_engine(max_slides=5)
