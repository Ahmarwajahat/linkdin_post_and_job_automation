import uuid
from typing import Literal
from pydantic import BaseModel, Field
from pypdf import PdfReader

from src.agents.visual_generator import generate_linkedin_visual
from src.db.cloud_db import get_past_topics
from src.utils.cloud_media import upload_visual_to_cloudinary
from src.utils.config import get_llm

_LECTURE_CONTEXT_CACHE = ""


class WeeklyTopics(BaseModel):
    topics: list[str] = Field(description="7 distinct, engaging daily LinkedIn post topics extracted from the material.")


class VisualSlide(BaseModel):
    slide_title: str = Field(description="Short punchy headline (max 8 words).")
    badge: str = Field(
        description="Short 2-3 word topic tag (e.g., 'SYSTEM ARCHITECTURE', 'TECH STACK', 'KEY INSIGHT'). Never include the word 'ANIMATED'."
    )
    layout_type: Literal["pipeline", "comparison", "cards"] = Field(
        description="Choose 'pipeline' for workflows/architectures (use 'Step Name: Detail' format), 'comparison' for before/after or tradeoffs, 'cards' for key takeaways."
    )
    style_name: Literal[
        "sunset_coral",
        "emerald_ivory",
        "royal_gold",
        "terracotta_cream",
        "forest_peach",
        "swiss_crimson",
        "obsidian_amber",
        "rose_slate",
    ] = Field(description="Pick the best visual color theme matching the tone of this slide.")
    is_animated: bool = Field(
        description="Set True ONLY if step-by-step animation enhances this slide (like a pipeline/workflow); False for static cards/comparisons."
    )
    slide_points: list[str] = Field(
        description="3-4 crisp points (for 'pipeline', format as 'Component: short role')."
    )


class GeneratedLinkedInPost(BaseModel):
    post_text: str = Field(
        description="Engaging, human-sounding LinkedIn post with a strong 1-line hook, clear takeaways, and 3-5 relevant hashtags."
    )
    slides: list[VisualSlide] = Field(
        description="2 to 6 structured visual slides tailored to the post content."
    )


def ingest_weekly_pdf(pdf_path: str) -> list[str]:
    """PDF read karke 7 fresh, non-repeating daily LinkedIn topics extract karta hai."""
    global _LECTURE_CONTEXT_CACHE
    reader = PdfReader(pdf_path)
    full_text = "\n".join((page.extract_text() or "") for page in reader.pages).strip()
    _LECTURE_CONTEXT_CACHE = full_text[:12000]

    past_topics = get_past_topics()
    llm = get_llm("gemini").with_structured_output(WeeklyTopics)

    res: WeeklyTopics = llm.invoke(
        f"""Extract 7 distinct, high-value daily LinkedIn post topics from these study/lecture notes.
Avoid repeating any of these past topics: {past_topics[-30:]}

Notes:
{_LECTURE_CONTEXT_CACHE[:8000]}"""
    )
    return res.topics[:7]


def create_post_with_visual(topic: str, max_slides: int = 5) -> dict:
    """Topic par LinkedIn post + model-decided diagrams/animations generate karke Cloudinary par upload karta hai."""
    safe_limit = min(max_slides, 9)
    llm = get_llm("gemini").with_structured_output(GeneratedLinkedInPost)

    context_snippet = _LECTURE_CONTEXT_CACHE[:5000] if _LECTURE_CONTEXT_CACHE else "General AI/ML Engineering context."
    draft: GeneratedLinkedInPost = llm.invoke(
        f"""Write a sharp, authentic LinkedIn post for an AI/ML Engineer on the topic below.
- Start with a strong 1-line hook (no cliché "I'm excited to share").
- Design between 2 and {safe_limit} visual slides.
- For each slide, intelligently choose:
  * `layout_type`: 'pipeline' (for step-by-step architecture/flow), 'comparison' (for tradeoffs/before-after), or 'cards' (for insights).
  * `style_name`: pick from the 8 designer palettes to keep visuals varied and eye-catching.
  * `is_animated`: True for workflows/pipelines where step-by-step reveal helps, False otherwise.
  * `badge`: short 2-3 word label (NEVER use the word 'ANIMATED').

Topic: {topic}

Reference Context:
{context_snippet}"""
    )

    visual_paths = []
    for idx, slide in enumerate(draft.slides[:safe_limit], start=1):
        local_path = generate_linkedin_visual(
            title=f"{idx}. {slide.slide_title}",
            key_points=slide.slide_points,
            filename=f"wk_{uuid.uuid4().hex[:6]}_s{idx}.png",
            badge=slide.badge,
            style_name=slide.style_name,
            layout_type=slide.layout_type,
            is_animated=slide.is_animated,
        )
        visual_paths.append(upload_visual_to_cloudinary(local_path))

    return {
        "topic": topic,
        "post_text": draft.post_text,
        "visual_paths": visual_paths,
    }