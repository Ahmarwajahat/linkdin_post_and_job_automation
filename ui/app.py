import sys
from pathlib import Path

ROOT_DIR = str(Path(__file__).resolve().parent.parent)
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

import base64
import os
from datetime import datetime, time, timedelta
import streamlit as st

# Cloud par restart ke baad data/cv.pdf auto-restore karein
if not Path("data/cv.pdf").exists() and os.getenv("CV_PDF_BASE64"):
    Path("data").mkdir(exist_ok=True)
    Path("data/cv.pdf").write_bytes(base64.b64decode(os.getenv("CV_PDF_BASE64")))

from src.agents.cv_ingestor import ingest_cv_pdf, load_cag_profile
from src.agents.github_content import create_post_from_github_repo
from src.agents.job_shortlister import (
    shortlist_jobs_batch,
    generate_job_prep_and_draft,
    generate_followup_email,
)
from src.agents.weekly_content import ingest_weekly_pdf, create_post_with_visual
from src.db.cloud_db import (
    log_application,
    list_applications,
    update_application_status,
    mark_followup_sent,
)
from src.mcp_servers.gmail_mcp import fetch_daily_job_notifications, send_application_with_cv
from src.utils.autostart import is_autostart_enabled, enable_autostart, disable_autostart
from src.utils.scheduler import (
    get_default_post_time,
    set_default_post_time,
    is_auto_publish_enabled,
    set_auto_publish_enabled,
    schedule_linkedin_post,
    update_post_schedule_time,
    list_scheduled_posts,
    _publish_job,
    get_scheduler,
)

st.set_page_config(page_title="CCP Agentic AI Career System", layout="wide", page_icon="🚀")
get_scheduler()

st.title("🚀 CCP Agentic AI Career System")
st.caption("Neon Cloud DB • Cloudinary Visuals • ATS Tailoring • GitHub-to-LinkedIn • Follow-Up Tracker")

# --- SIDEBAR: CV + SYSTEM STARTUP ---
st.sidebar.header("📄 CV Management")
uploaded_cv = st.sidebar.file_uploader("Upload your CV PDF", type=["pdf"])
if uploaded_cv:
    Path("data").mkdir(exist_ok=True)
    with open("data/cv.pdf", "wb") as f:
        f.write(uploaded_cv.getbuffer())
    with st.sidebar.spinner("Ingesting CV into ChromaDB & extracting KAG..."):
        res = ingest_cv_pdf("data/cv.pdf")
        st.sidebar.success(f"Indexed {res['chunks_indexed']} chunks!")

cag = load_cag_profile()
if cag:
    st.sidebar.info(f"Loaded: **{cag.get('candidate_name')}**\n\nDomain: {cag.get('core_domain')}")
else:
    st.sidebar.warning("Pehle apni CV PDF upload karein.")

if not os.getenv("IS_CLOUD"):
    st.sidebar.markdown("---")
    st.sidebar.header("⚙️ Laptop Startup Mode")
    auto_boot = is_autostart_enabled()
    mode = st.sidebar.radio(
        "App Run Mode:",
        ["Manual (Run yourself)", "Auto-Start on Laptop Boot"],
        index=1 if auto_boot else 0,
    )
    if mode == "Auto-Start on Laptop Boot" and not auto_boot:
        st.sidebar.success(enable_autostart())
    elif mode == "Manual (Run yourself)" and auto_boot:
        st.sidebar.info(disable_autostart())

# --- TABS ---
tab1, tab2, tab3, tab4 = st.tabs([
    "🎯 Jobs, Remote & Scholarships",
    "📚 LinkedIn Studio (PDF & GitHub)",
    "☁️ Cloud Queue & Controls",
    "📋 Application & Follow-Up Tracker",
])

# ================= TAB 1: JOBS, REMOTE, SCHOLARSHIPS & ATS TAILORING =================
with tab1:
    st.subheader("Fetch & Match Opportunities (Jobs, Remote & Scholarships)")
    c_days, c_thresh, c_btn = st.columns([1, 1, 1])
    days_back = c_days.number_input("Last N Days", min_value=1, max_value=14, value=3)
    threshold = c_thresh.slider("Match Threshold (%)", min_value=40, max_value=95, value=65, step=5)

    if c_btn.button("🔍 Fetch & Filter", type="primary", use_container_width=True):
        with st.spinner("Gmail scan aur AI matching chal rahi hai..."):
            notifs = fetch_daily_job_notifications(days=int(days_back), max_emails=15)
            if notifs:
                shortlisted, rejected = shortlist_jobs_batch(notifs, threshold=threshold)
                st.session_state.shortlisted = shortlisted
                st.session_state.rejected = rejected
            else:
                st.info("Koi notifications nahi milay.")

    if st.session_state.get("shortlisted") is not None:
        s_list = st.session_state.shortlisted
        r_list = st.session_state.rejected
        st.success(f"Matched: **{len(s_list)}** (≥ {threshold}%) | Filtered Out: **{len(r_list)}**")

        if s_list:
            idx = st.selectbox(
                "Select Matched Opportunity:",
                range(len(s_list)),
                format_func=lambda i: f"[{s_list[i]['opportunity_type']} | {s_list[i]['match_score']}%] {s_list[i]['role_title']}",
            )
            job_data = s_list[idx]
            st.markdown(f"### 🔍 {job_data['role_title']} (`{job_data['opportunity_type']}`)")
            st.text_area("Notification Content:", job_data["content"], height=130, disabled=True)

            if st.button("Analyze Requirements, ATS Tailoring & Draft Application"):
                with st.spinner("Requirements, ATS CV bullets aur email draft ban raha hai..."):
                    st.session_state.job_prep = generate_job_prep_and_draft(job_data["content"])

            if st.session_state.get("job_prep"):
                prep = st.session_state.job_prep
                if prep.get("cv_only_application"):
                    st.success("✅ **Sirf CV chahiye!** Aap direct approve karke neeche se 1-click apply kar sakte hain.")
                else:
                    st.warning("📋 **Extra Requirements Hain:** Neeche dekhein kya chahiye aur kahan se milega.")

                col1, col2 = st.columns(2)
                with col1:
                    st.markdown("#### 📌 Required Documents / Skills")
                    for r in prep.get("required_items", []):
                        st.markdown(f"- {r}")

                    st.markdown("#### 🧭 Kahan Se Milega (Where to Get Them)")
                    for w in prep.get("where_to_get_them", []):
                        st.markdown(f"- {w}")

                    st.markdown("#### 🎯 ATS CV Tailoring (Job-Specific)")
                    if prep.get("ats_keywords"):
                        st.markdown("**Top ATS Keywords:** " + ", ".join(f"`{k}`" for k in prep["ats_keywords"]))
                    if prep.get("tailored_summary"):
                        st.info(f"**Tailored Summary:** {prep['tailored_summary']}")
                    for b in prep.get("tailored_cv_bullets", []):
                        st.markdown(f"- {b}")

                    st.markdown("#### ❓ Likely Interview Questions")
                    for q in prep.get("interview_questions", []):
                        st.markdown(f"- *{q}*")

                with col2:
                    st.markdown("#### ✉️ Application Email Draft (HITL Approval)")
                    to_email = st.text_input("Recipient Email:", value=prep.get("recruiter_email") or "")
                    subject = st.text_input("Subject:", value=prep.get("email_subject", ""))
                    body = st.text_area("Body:", value=prep.get("email_body", ""), height=260)

                    if st.button("✅ Approve, Send with CV & Log to Tracker", type="primary"):
                        if not to_email:
                            st.error("Recipient email enter karein.")
                        else:
                            with st.spinner("Sending via Gmail MCP & logging to Neon DB..."):
                                res_msg = send_application_with_cv(to_email, subject, body, "data/cv.pdf")
                                log_application(
                                    role_title=job_data["role_title"],
                                    opportunity_type=job_data["opportunity_type"],
                                    recruiter_email=to_email,
                                    subject=subject,
                                )
                                st.success(f"{res_msg} (Logged in Application Tracker!)")

        if r_list:
            with st.expander(f"View {len(r_list)} Filtered Notifications"):
                for r in r_list:
                    st.markdown(f"❌ **[{r.get('opportunity_type', 'Other')}] {r.get('role_title')}** ({r['match_score']}%) — *{r['reason']}*")

# ================= TAB 2: LINKEDIN STUDIO (PDF + GITHUB REPO) =================
with tab2:
    st.subheader("LinkedIn Content Studio (Weekly PDF & GitHub Repo → Cloudinary)")

    g1, g2 = st.columns(2)
    curr_def_str = get_default_post_time()
    h, m = map(int, curr_def_str.split(":"))
    new_def_time = g1.time_input("🕒 Default Daily Post Time:", value=time(h, m))
    if new_def_time.strftime("%H:%M") != curr_def_str:
        set_default_post_time(new_def_time.strftime("%H:%M"))
        st.toast(f"Default daily time updated to {new_def_time.strftime('%H:%M')}!")

    auto_pub = g2.toggle("🟢 Auto-Publish Enabled (Turn OFF to Pause/Stop)", value=is_auto_publish_enabled())
    if auto_pub != is_auto_publish_enabled():
        set_auto_publish_enabled(auto_pub)
        st.toast("Auto-Publish " + ("ENABLED" if auto_pub else "PAUSED"))

    st.markdown("---")
    src_mode = st.radio("Content Source:", ["📄 Weekly Lecture PDF", "💻 GitHub Repository URL"], horizontal=True)

    if src_mode == "💻 GitHub Repository URL":
        gh_col1, gh_col2 = st.columns([3, 1])
        repo_url = gh_col1.text_input("Public GitHub Repo URL:", placeholder="https://github.com/Ahmarwajahat/realtime-network-threat-detector")
        gh_slides = gh_col2.slider("Slides Count", 4, 9, 5)
        if st.button("🚀 Generate 'What I Built' Post from GitHub", type="primary"):
            if not repo_url.strip():
                st.error("GitHub repo URL enter karein.")
            else:
                with st.spinner("Reading GitHub README & generating cohesive carousel visuals..."):
                    st.session_state.generated_post = create_post_from_github_repo(repo_url, max_slides=gh_slides)
    else:
        pdf_col1, pdf_col2 = st.columns([3, 1])
        lecture_file = pdf_col1.file_uploader("Upload Weekly Lecture PDF (.pdf)", type=["pdf"], key="lec_up")
        pdf_slides = pdf_col2.slider("Slides Count", 4, 9, 5, key="pdf_slides_cnt")

        if lecture_file:
            Path("data").mkdir(exist_ok=True)
            with open("data/lecture_temp.pdf", "wb") as f:
                f.write(lecture_file.getbuffer())
            if st.button("Extract 7-Day Topics from PDF", type="primary"):
                with st.spinner("Indexing PDF & extracting 7 daily topics..."):
                    st.session_state.weekly_topics = ingest_weekly_pdf("data/lecture_temp.pdf")

        if st.session_state.get("weekly_topics"):
            topics = st.session_state.weekly_topics
            st.success(f"Extracted **{len(topics)}** topics for the week!")

            if st.button("🚀 Generate & Auto-Schedule Full 7-Day Week at Default Time"):
                prog = st.progress(0)
                start_date = datetime.now().date()
                for i, t in enumerate(topics[:7]):
                    post_data = create_post_with_visual(t, max_slides=pdf_slides)
                    run_dt = datetime.combine(start_date + timedelta(days=i), new_def_time)
                    schedule_linkedin_post(t, post_data["post_text"], post_data["visual_paths"], run_dt)
                    prog.progress((i + 1) / min(len(topics), 7))
                st.success("Poora 7-day week Cloudinary visuals ke saath Neon DB mein schedule ho gaya!")

            st.markdown("#### Ya Single Topic Review & Customize Karein:")
            chosen_topic = st.selectbox("Select Topic:", topics)
            if st.button("Generate Single Post & Visuals"):
                with st.spinner("Generating rich post & unified carousel visuals..."):
                    st.session_state.generated_post = create_post_with_visual(chosen_topic, max_slides=pdf_slides)

    if st.session_state.get("generated_post"):
        post_data = st.session_state.generated_post
        st.markdown("### 🎨 Select / Deselect Carousel Slides (Unified Theme)")
        visual_urls = post_data.get("visual_paths", [])
        selected_urls = []
        if visual_urls:
            # Clean 3-column grid so 5-9 slides stay big and crisp
            for row_start in range(0, len(visual_urls), 3):
                row_urls = visual_urls[row_start : row_start + 3]
                cols = st.columns(3)
                for col_idx, url in enumerate(row_urls):
                    slide_num = row_start + col_idx + 1
                    with cols[col_idx]:
                        st.image(url, use_container_width=True)
                        if st.checkbox(f"Include Slide {slide_num}", value=True, key=f"chk_{slide_num}_{url}"):
                            selected_urls.append(url)

        edited_text = st.text_area("Post Text:", value=post_data["post_text"], height=300)
        d_col, t_col = st.columns(2)
        s_date = d_col.date_input("Date", datetime.now().date())
        s_time = t_col.time_input("Time (Default auto-applied, override anytime):", value=new_def_time)
        run_dt = datetime.combine(s_date, s_time)

        if st.button("💾 Save & Schedule to Cloud (Neon)", type="primary"):
            schedule_linkedin_post(post_data["topic"], edited_text, selected_urls, run_dt)
            st.success(f"Scheduled with {len(selected_urls)} slide(s) for {run_dt.strftime('%Y-%m-%d %H:%M')}!")

# ================= TAB 3: CLOUD QUEUE & OVERRIDES =================
with tab3:
    st.subheader("☁️ Neon Cloud Queue (Persists even when Laptop is OFF)")
    posts = list_scheduled_posts()
    if posts:
        for p in posts:
            with st.container(border=True):
                c_info, c_img = st.columns([2, 1])
                with c_info:
                    st.markdown(f"📌 **{p['topic']}**")
                    st.markdown(f"🕒 **Scheduled:** `{p['scheduled_time']}` | **Status:** `{p['status']}`")

                    if p["status"] != "PUBLISHED":
                        b1, b2, b3 = st.columns([1, 1, 1])
                        new_d = b1.date_input("New Date", datetime.now().date(), key=f"d_{p['id']}")
                        new_t = b2.time_input("New Time", time(18, 0), key=f"t_{p['id']}")
                        if b3.button("🔄 Update Time", key=f"upd_{p['id']}"):
                            update_post_schedule_time(p["id"], datetime.combine(new_d, new_t))
                            st.rerun()

                        if st.button("🚀 Publish Now", key=f"pub_{p['id']}", type="primary"):
                            _publish_job(p["id"], force=True)
                            st.rerun()

                with c_img:
                    for vp in p.get("visual_paths", []):
                        st.image(vp, width=160)
    else:
        st.info("Neon DB mein abhi koi scheduled post nahi hai.")

# ================= TAB 4: APPLICATION & FOLLOW-UP TRACKER =================
with tab4:
    st.subheader("📋 Application & Follow-Up Tracker (Neon DB)")
    apps = list_applications()
    if apps:
        for app in apps:
            applied_dt = app["applied_at"]
            days_elapsed = (datetime.now() - applied_dt.replace(tzinfo=None)).days if applied_dt else 0
            needs_followup = app["status"] == "APPLIED" and days_elapsed >= 5

            with st.container(border=True):
                c1, c2 = st.columns([2, 1])
                with c1:
                    badge = "🔔 **Follow-up Due!**" if needs_followup else ""
                    st.markdown(f"**{app['role_title']}** (`{app['opportunity_type']}`) {badge}")
                    st.caption(f"To: `{app['recruiter_email']}` | Applied: `{str(applied_dt)[:10]}` ({days_elapsed} days ago)")
                with c2:
                    statuses = ["APPLIED", "FOLLOWED_UP", "INTERVIEW", "OFFER", "REJECTED"]
                    curr_idx = statuses.index(app["status"]) if app["status"] in statuses else 0
                    new_st = st.selectbox("Status", statuses, index=curr_idx, key=f"st_{app['id']}")
                    if new_st != app["status"]:
                        update_application_status(app["id"], new_st)
                        st.rerun()

                if app["recruiter_email"] and app["status"] in ("APPLIED", "FOLLOWED_UP"):
                    if st.button("✉️ Draft Polite Follow-Up Email", key=f"fu_btn_{app['id']}"):
                        with st.spinner("Drafting follow-up email..."):
                            st.session_state[f"fu_draft_{app['id']}"] = generate_followup_email(
                                app["role_title"], str(applied_dt)[:10]
                            )

                if st.session_state.get(f"fu_draft_{app['id']}"):
                    fu = st.session_state[f"fu_draft_{app['id']}"]
                    fu_subj = st.text_input("Follow-Up Subject", value=fu["subject"], key=f"fus_{app['id']}")
                    fu_body = st.text_area("Follow-Up Body", value=fu["body"], height=140, key=f"fub_{app['id']}")
                    if st.button("📤 Send Follow-Up Now", key=f"send_fu_{app['id']}", type="primary"):
                        send_application_with_cv(app["recruiter_email"], fu_subj, fu_body, "data/cv.pdf")
                        mark_followup_sent(app["id"])
                        st.session_state.pop(f"fu_draft_{app['id']}", None)
                        st.success("Follow-up sent & status updated!")
                        st.rerun()
    else:
        st.info("Abhi koi application log nahi hui. Tab 1 se jab aap apply karenge, wo khud yahan track hogi.")
