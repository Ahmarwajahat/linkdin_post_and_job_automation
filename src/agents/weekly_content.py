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
    topics: list[str] = Field(
        description="7 distinct, engaging daily LinkedIn post topics extracted from the material."
    )


class VisualSlide(BaseModel):
    slide_title: str = Field(description="Short punchy headline (max 8 words).")
    badge: str = Field(
        description="Short 2-3 word topic tag (e.g., 'THE PROBLEM', 'SYSTEM ARCHITECTURE', 'BEFORE VS AFTER', 'KEY TAKEAWAYS'). Never include the word 'ANIMATED'."
    )
    layout_type: Literal["pipeline", "comparison", "cards"] = Field(
        description="Choose 'pipeline' for workflows/architectures (use 'Step Name: Detail' format), 'comparison' for before/after or tradeoffs, 'cards' for hooks or key takeaways."
    )
    is_animated: bool = Field(
        description="Set True ONLY for step-by-step 'pipeline' slides where progressive reveal adds clarity; False for static cards/comparisons."
    )
    slide_points: list[str] = Field(
        description="3 to 4 crisp, high-value points (max 12-14 words each). For 'pipeline', strictly use 'Component: short role' format."
    )


class GeneratedLinkedInPost(BaseModel):
    post_text: str = Field(
        description=(
            "A well-structured, authentic LinkedIn post (180 to 280 words) with clear paragraph spacing:\n"
            "1. Scroll-stopping 1-line hook (NO clichés like 'I am excited to share').\n"
            "2. The core problem or concept explained simply.\n"
            "3. Technical breakdown / 3-4 concise bullet points of how it works or why it matters.\n"
            "4. Practical takeaway + 1 engaging closing question for comments.\n"
            "5. 4-5 relevant hashtags at the bottom."
        )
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
    ] = Field(
        description="Pick ONE cohesive designer color theme for the ENTIRE post so all slides look unified and visually harmonious."
    )
    slides: list[VisualSlide] = Field(
        description="A cohesive multi-slide visual deck following a clear narrative flow (Problem -> Architecture/Workflow -> Comparison/Tradeoffs -> Key Results)."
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
    """Detailed LinkedIn post + cohesive multi-slide flow generate karke Cloudinary par upload karta hai."""
    target_slides = max(4, min(max_slides, 9))
    llm = get_llm("gemini").with_structured_output(GeneratedLinkedInPost)

    context_snippet = (
        _LECTURE_CONTEXT_CACHE[:5000]
        if _LECTURE_CONTEXT_CACHE
        else "General AI/ML Engineering context."
    )
    draft: GeneratedLinkedInPost = llm.invoke(
        f"""Write a high-impact, authentic LinkedIn post for an AI/ML Engineer on the topic below.

STRICT POST REQUIREMENTS:
- Length: 180 to 280 words (do NOT write a short 3-line post).
- Structure with clean line breaks:
  1. Strong 1-line hook (never use "I'm excited to share" or "Thrilled to announce").
  2. Context / Problem statement (2-3 lines).
  3. Technical deep-dive with 3-4 punchy bullet points.
  4. Real-world takeaway + 1 short question to invite discussion.
  5. 4-5 relevant hashtags.

STRICT VISUAL SLIDE FLOW REQUIREMENTS:
- Generate EXACTLY {target_slides} slides that tell a complete story in order:
  * Slide 1: The Hook / Core Problem (layout_type='cards', is_animated=False)
  * Slide 2 & 3: Architecture / Step-by-Step Workflow (layout_type='pipeline', format points as 'Component: Role', is_animated=True)
  * Slide 4: Before vs After OR Tradeoffs (layout_type='comparison', is_animated=False)
  * Remaining Slide(s): Real-World Impact & Key Takeaways (layout_type='cards', is_animated=False)
- Choose ONE `style_name` for the entire post so every slide matches cleanly.
- Never include the word 'ANIMATED' in any badge.

Topic: {topic}

Reference Context:
{context_snippet}"""
    )

    visual_paths = []
    for idx, slide in enumerate(draft.slides[:target_slides], start=1):
        local_path = generate_linkedin_visual(
            title=f"{idx}. {slide.slide_title}",
            key_points=slide.slide_points,
            filename=f"wk_{uuid.uuid4().hex[:6]}_s{idx}.png",
            badge=slide.badge,
            style_name=draft.style_name,  # Poore post ke liye ek hi cohesive theme
            layout_type=slide.layout_type,
            is_animated=slide.is_animated,
        )
        visual_paths.append(upload_visual_to_cloudinary(local_path))

    return {
        "topic": topic,
        "post_text": draft.post_text,
        "visual_paths": visual_paths,
    }
