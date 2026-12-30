import uuid
from pathlib import Path
from pydantic import BaseModel, Field
from pypdf import PdfReader
from src.agents.visual_generator import generate_linkedin_visual
from src.db.cloud_db import get_past_topics
from src.db.vector_store import get_vector_store
from src.utils.cloud_media import upload_visual_to_cloudinary
from src.utils.config import get_llm

LECTURE_COLLECTION = "weekly_lectures"


class WeeklyTopicPlan(BaseModel):
    topics: list[str] = Field(
        description="Exactly 7 distinct, high-value LinkedIn post topics (Day 1 to Day 7) extracted from the weekly lecture PDF."
    )


class SingleFreshTopic(BaseModel):
    topic: str = Field(
        description="One fresh, specific, practical AI/ML/Agentic AI LinkedIn topic."
    )


class VisualSlide(BaseModel):
    slide_title: str = Field(description="Short punchy headline (max 8 words).")
    slide_points: list[str] = Field(description="3-4 crisp bullet points (max 12 words each).")


class GeneratedLinkedInPost(BaseModel):
    slides: list[VisualSlide] = Field(
        description="Between 1 and 5 distinct visual infographic cards depending on topic depth (1-2 for quick tips, 3-5 for deep technical breakdowns)."
    )
    post_text: str = Field(
        description="Engaging, human-sounding LinkedIn post (120-180 words) with 3-5 relevant hashtags."
    )


def ingest_weekly_pdf(pdf_path: str | Path) -> list[str]:
    """Weekly ML/AI PDF ko ChromaDB mein index karta hai aur 7 naye (non-repeating) topics nikalta hai."""
    reader = PdfReader(str(pdf_path))
    full_text = "\n".join(page.extract_text() or "" for page in reader.pages).strip()
    if not full_text:
        raise ValueError("Lecture PDF se text extract nahi ho saka.")

    words = full_text.split()
    chunks = [" ".join(words[i : i + 400]) for i in range(0, len(words), 350)]
    vs = get_vector_store()
    vs.clear_collection(LECTURE_COLLECTION)
    vs.upsert_texts(
        collection_name=LECTURE_COLLECTION,
        texts=chunks,
        metadatas=[{"source": Path(pdf_path).name, "chunk": i} for i in range(len(chunks))],
        ids=[f"lec_{i}" for i in range(len(chunks))],
    )

    past_topics = get_past_topics()
    avoid_block = "\n".join(f"- {t}" for t in past_topics) if past_topics else "None"

    llm = get_llm("gemini").with_structured_output(WeeklyTopicPlan)
    plan: WeeklyTopicPlan = llm.invoke(
        f"""Extract 7 distinct, practical LinkedIn post topics (Day 1 to Day 7) from this weekly ML/AI lecture.
STRICT RULE: Do NOT repeat or closely duplicate any of these previously covered topics:
{avoid_block}

Lecture Content:
{full_text[:12000]}"""
    )
    return plan.topics


def create_post_with_visual(topic: str, max_slides: int = 5) -> dict:
    """Topic ki zaroorat ke hisaab se 1 se max_slides (default 5, LinkedIn max 9) visual cards banata hai aur Cloudinary par upload karta hai."""
    safe_limit = min(max_slides, 9)  # LinkedIn ugcPosts API max 9 images per post
    vs = get_vector_store()
    matches = vs.query(LECTURE_COLLECTION, topic, top_k=3)
    context = (
        "\n\n".join(m["text"] for m in matches)
        if matches
        else "No lecture context provided; use practical AI/ML engineering knowledge."
    )

    llm = get_llm("gemini").with_structured_output(GeneratedLinkedInPost)
    draft: GeneratedLinkedInPost = llm.invoke(
        f"""Write a sharp, authentic LinkedIn post for an AI engineer sharing practical insights.
Design between 1 and {safe_limit} distinct visual infographic cards based on how much depth the topic genuinely needs
(do NOT pad with fluff—use 1-2 cards for concise ideas, 3-{safe_limit} for multi-step or deep technical topics).
No robotic clichés. Keep it practical and insightful.

Topic: {topic}

Context:
{context}"""
    )

    visual_paths = []
    for idx, slide in enumerate(draft.slides[:safe_limit], start=1):
        local_path = generate_linkedin_visual(
            title=f"{idx}. {slide.slide_title}",
            key_points=slide.slide_points,
            filename=f"visual_{uuid.uuid4().hex[:6]}_s{idx}.png",
        )
        cloud_url = upload_visual_to_cloudinary(local_path)
        visual_paths.append(cloud_url)

    return {
        "topic": topic,
        "post_text": draft.post_text,
        "visual_paths": visual_paths,
    }


def generate_fresh_daily_post(max_slides: int = 5) -> dict:
    """Bina PDF ke bhi Neon DB history check karke 1 bilkul naya AI/ML post + dynamic Cloudinary visuals banata hai."""
    past_topics = get_past_topics()
    avoid_block = "\n".join(f"- {t}" for t in past_topics) if past_topics else "None"

    llm = get_llm("gemini").with_structured_output(SingleFreshTopic)
    res: SingleFreshTopic = llm.invoke(
        f"""Suggest 1 fresh, practical LinkedIn post topic for an AI/ML Engineer (covering LLMs, RAG, Agentic AI, Deep Learning, or Python engineering).
STRICT RULE: Must be completely NEW and NOT similar to any of these past topics:
{avoid_block}"""
    )
    return create_post_with_visual(res.topic, max_slides=max_slides)
