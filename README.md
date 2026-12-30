<div align="center">

# 🚀 CCP Agentic AI Career & Personal Branding System

**An autonomous, cloud-backed Agentic AI ecosystem for Job & Scholarship Matching, ATS CV Tailoring, Application Tracking, and Automated LinkedIn Content Creation.**

[![Python](https://img.shields.io/badge/Python-3.11+-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://python.org)
[![Streamlit](https://img.shields.io/badge/Streamlit-Dashboard-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white)](https://streamlit.io)
[![Neon](https://img.shields.io/badge/Neon-PostgreSQL-00E599?style=for-the-badge&logo=postgresql&logoColor=black)](https://neon.tech)
[![Cloudinary](https://img.shields.io/badge/Cloudinary-Media_CDN-3448C5?style=for-the-badge&logo=cloudinary&logoColor=white)](https://cloudinary.com)
[![LangChain](https://img.shields.io/badge/LangChain-MCP_Agents-1C3C3C?style=for-the-badge&logo=langchain&logoColor=white)](https://langchain.com)
[![Gemini](https://img.shields.io/badge/Google_Gemini-LLM-4285F4?style=for-the-badge&logo=google&logoColor=white)](https://ai.google.dev)

</div>

---

## 🌟 Overview

Managing a tech career as a student or engineer requires juggling job hunting, scholarship applications, CV tailoring, follow-ups, and consistent LinkedIn personal branding. **CCP Agentic AI Career System** automates this entire workflow using **Model Context Protocol (MCP) servers**, **Retrieval-Augmented Generation (RAG)**, and **Human-in-the-Loop (HITL)** approval gates—backed by **Neon PostgreSQL** and **Cloudinary** so your data and visuals persist in the cloud.

---

## 🏗️ System Architecture

```mermaid
flowchart TB
    subgraph Inputs ["📥 Data Sources"]
        CV["📄 Candidate CV (PDF)"]
        GMAIL["📧 Gmail Alerts (Jobs / Remote / Scholarships)"]
        PDF["📚 Weekly Lecture PDF"]
        GH["💻 Public GitHub Repository"]
    end

    subgraph Brain ["🧠 Agentic AI Core (Gemini / Groq + LangChain)"]
        INGEST["CV Ingestor & KAG Profile"]
        MATCH["Opportunity Shortlister & ATS Tailor"]
        CONTENT["Content & Visual Generator (1–9 Slides)"]
        FOLLOW["Follow-Up Email Drafter"]
    end

    subgraph Storage ["☁️ Hybrid Cloud & Vector Storage"]
        CHROMA[("ChromaDB\n(Local Vector Store)")]
        NEON[("Neon PostgreSQL\n(Queue, History & Tracker)")]
        CLOUD[("Cloudinary CDN\n(Visual Hosting)")]
    end

    subgraph Actions ["🚀 MCP Servers & Automation (HITL)"]
        UI["🖥️ Streamlit Control Center"]
        GMCP["Gmail MCP Server\n(Send CV & Follow-ups)"]
        LMCP["LinkedIn MCP Server\n(UGC & Assets API)"]
        CRON["⏱️ Cloud Auto-Publisher\n(APScheduler / GitHub Actions)"]
    end

    CV --> INGEST --> CHROMA
    GMAIL --> MATCH --> UI
    PDF --> CONTENT
    GH --> CONTENT
    CONTENT --> CLOUD
    CONTENT --> NEON
    NEON <--> CRON --> LMCP
    UI -->|"HITL Approve"| GMCP --> NEON
    NEON --> FOLLOW --> UI
```

---

## ✨ Key Features

### 🎯 1. Smart Opportunity Matching & ATS CV Tailoring
* **Multi-Category Filtering:** Scans Gmail notifications (including LinkedIn Job Alerts and Scholarship newsletters) and scores **Onsite Jobs, Remote Roles, Internships, and Scholarships** against your CV profile with a customizable match threshold.
* **Requirements & "Where to Get Them" Guide:** Extracts exact required documents/skills and generates an actionable guide on where to obtain each requirement.
* **CV-Only 1-Click Detection:** Automatically flags opportunities that only require a CV + email so you can approve and apply immediately via Gmail MCP.
* **Job-Specific ATS Tailoring:** Extracts top ATS keywords and rewrites a tailored professional summary plus 3–4 aligned CV project bullets for every matched role.

### 📋 2. Application & Follow-Up Tracker (Neon DB)
* Automatically logs every sent application (`APPLIED`, `FOLLOWED_UP`, `INTERVIEW`, `OFFER`, `REJECTED`) in **Neon PostgreSQL**.
* Highlights applications where **5+ days** have passed without a response and drafts a polite, non-pushy follow-up email with one click.

### 📚 3. LinkedIn Content Studio (PDF & GitHub $\rightarrow$ Visuals)
* **Weekly Lecture PDF $\rightarrow$ 7-Day Batch:** Extracts 7 distinct daily topics from a weekly PDF and auto-schedules a full week of posts.
* **GitHub Repo $\rightarrow$ "What I Built" Post:** Paste any public GitHub repository URL—the agent reads the `README.md` and metadata to craft a technical breakdown post with architecture visual cards.
* **Anti-Repeat Memory:** Queries Neon DB history before generating new topics so no topic is ever duplicated.
* **Dynamic Visual Slides (1–9 Images):** Automatically decides the ideal number of infographic cards based on topic depth and uploads them directly to **Cloudinary**.

### ☁️ 4. Cloud Queue, Safety Controls & Auto-Start
* **Global & Per-Post Scheduling:** Set a default daily posting time or override individual post schedules from the Cloud Queue tab.
* **Master Pause Switch:** Toggle **Auto-Publish ON/OFF** anytime to prevent accidental live posting during testing.
* **Laptop-OFF Ready:** Includes `scripts/run_cloud_publisher.py` for serverless cron execution (e.g., GitHub Actions) with an automatic daily fresh-post fallback.
* **Linux Boot Auto-Start:** Built-in sidebar toggle to enable/disable desktop autostart on Linux.

---

## 🛠️ Tech Stack

| Layer | Technologies |
| :--- | :--- |
| **LLM & Orchestration** | Google Gemini API, Groq API, LangChain, Pydantic (Structured Outputs) |
| **Protocols & Integrations** | Model Context Protocol (MCP), Gmail API, LinkedIn UGC & Assets API, GitHub REST API |
| **Databases & Storage** | Neon Serverless PostgreSQL (`psycopg2`), ChromaDB (Vector RAG), Cloudinary CDN |
| **Frontend & Automation** | Streamlit, APScheduler, GitHub Actions (Optional Cloud Cron) |
| **Document & Visuals** | PyPDF, Pillow (Custom Infographic Card Engine) |

---

## 📂 Project Structure

```text
ccp-agentic-career/
├── ui/
│   └── app.py                      # 4-Tab Streamlit Control Center (HITL Dashboard)
├── scripts/
│   └── run_cloud_publisher.py      # Standalone Cloud Publisher & Daily Auto-Fallback
├── src/
│   ├── agents/
│   │   ├── cv_ingestor.py          # CV PDF parser, ChromaDB indexing & KAG extraction
│   │   ├── job_shortlister.py      # Opportunity filter, ATS tailoring & follow-up drafter
│   │   ├── weekly_content.py       # 7-day anti-repeat content engine & daily fallback
│   │   ├── github_content.py       # GitHub README -> LinkedIn post & visuals generator
│   │   └── visual_generator.py     # Dynamic infographic slide renderer
│   ├── db/
│   │   ├── cloud_db.py             # Neon PostgreSQL schema, queue & application tracker
│   │   └── vector_store.py         # ChromaDB wrapper for CV & lecture RAG
│   ├── mcp_servers/
│   │   ├── gmail_mcp.py            # Gmail notification fetcher & CV email sender
│   │   └── linkedin_mcp.py         # LinkedIn Assets/UGC publisher (Local & Cloudinary URLs)
│   └── utils/
│       ├── cloud_media.py          # Cloudinary image upload utility
│       ├── scheduler.py            # Neon-backed APScheduler poller & controls
│       ├── autostart.py            # Linux .desktop autostart manager
│       └── config.py               # LLM router & environment configuration
├── data/                           # Local temp storage (CV, generated visuals, ChromaDB)
├── .env.example                    # Environment variables template
└── requirements.txt                # Python dependencies
```

---

## ⚡ Quick Start

### 1. Clone & Set Up Environment
```bash
git clone [https://github.com/Ahmarwajahat/ccp-agentic-career.git](https://github.com/Ahmarwajahat/ccp-agentic-career.git)
cd ccp-agentic-career

python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 2. Configure Environment Variables
Create a `.env` file in the root directory:
```env
# LLM Keys
GOOGLE_API_KEY=your_gemini_api_key
GROQ_API_KEY=your_groq_api_key

# Neon PostgreSQL
DATABASE_URL=postgresql://user:password@ep-xxx.neon.tech/neondb?sslmode=require

# Cloudinary Media Hosting
CLOUDINARY_CLOUD_NAME=your_cloud_name
CLOUDINARY_API_KEY=your_api_key
CLOUDINARY_API_SECRET=your_api_secret

# LinkedIn API
LINKEDIN_ACCESS_TOKEN=your_linkedin_oauth_token
```
*(Ensure your Gmail OAuth `credentials.json` is placed in the project root for Gmail MCP).*

### 3. Launch the Dashboard
```bash
PYTHONPATH=. streamlit run ui/app.py
```
Open **`http://localhost:8501`** in your browser.

### 4. (Optional) Run Cloud Publisher Manually / via Cron
```bash
PYTHONPATH=. python3 scripts/run_cloud_publisher.py
```

---

## 🛡️ Safety & Privacy
* **Human-in-the-Loop (HITL):** No job application email is sent without explicit user approval.
* **Auto-Publish Toggle:** Turn off **Auto-Publish** in Tab 2 anytime to keep all generated LinkedIn posts in draft/queue mode.
* **Zero Secrets in Git:** Ensure `.env`, `token.json`, `credentials.json`, and `data/cv.pdf` are listed in `.gitignore` before pushing.

---

## 👤 Author

**Ahmar Wajahat**  
BS Artificial Intelligence | AI/ML Engineer  
[![GitHub](https://img.shields.io/badge/GitHub-Ahmarwajahat-181717?style=flat-square&logo=github)](https://github.com/Ahmarwajahat)
