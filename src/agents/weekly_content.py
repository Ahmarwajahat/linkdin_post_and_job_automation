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
    slide_title: str = Field(description="Clear, punchy headline (max 7 words).")
    subtitle: str = Field(
        description="One concise explanatory sentence (10-16 words) that sets up the slide like a teacher."
    )
    badge: str = Field(
        description="Short 2-3 word section label (e.g., 'THE PROBLEM', 'HOW IT WORKS', 'BEFORE VS AFTER', 'KEY TAKEAWAYS')."
    )
    layout_type: Literal["pipeline", "comparison", "cards"] = Field(
        description="Use 'pipeline' for step-by-step architecture/flow, 'comparison' for before vs after, 'cards' for concept breakdowns & takeaways."
    )
    slide_points: list[str] = Field(
        description="3 to 4 educational points. ALWAYS format each point as 'Bold Heading: Clear 1-sentence explanation (12-18 words)'."
    )


class GeneratedLinkedInPost(BaseModel):
    post_text: str = Field(
        description=(
            "A rich, mentor-style LinkedIn post between 200 and 280 words with clean paragraph spacing:\n"
            "- Hook (1-2 lines): Curiosity-driven or problem-focused opener (NO clichés like 'Excited to share').\n"
            "- Clear Explanation (1 short paragraph): Explain the concept simply as if teaching a peer.\n"
            "- Breakdown (3-4 bullet points using '→'): Walk through the exact steps/insights shown in the slides.\n"
            "- Takeaway + Question (2 lines): Practical lesson + an engaging question for comments.\n"
            "- Hashtags: 4-5 relevant hashtags at the bottom."
        )
    )
    style_name: Literal[
        "obsidian_amber",
        "emerald_ivory",
        "sunset_coral",
        "royal_gold",
        "terracotta_cream",
        "forest_peach",
        "swiss_crimson",
        "rose_slate",
    ] = Field(
        description="Choose ONE cohesive designer palette for the ENTIRE carousel so every slide looks unified."
    )
    slides: list[VisualSlide] = Field(
        description="A cohesive multi-slide teaching carousel matching the post_text."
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


def _ensure_rich_post_text(post_text: str, topic: str, slides: list[VisualSlide]) -> str:
    """Agar LLM short 2-line post de de, to usay force karke 200-260 words ki teaching post mein expand karta hai."""
    if len(post_text.split()) >= 140:
        return post_text

    slide_summary = "\n".join(
        f"- {s.slide_title}: {s.subtitle} ({'; '.join(s.slide_points)})" for s in slides
    )
    llm = get_llm("gemini")
    expanded = llm.invoke(
        f"""Rewrite and expand this LinkedIn post so it is 200 to 260 words long, engaging, and explains the topic like a helpful AI engineer teaching peers.
It MUST match the carousel slides below. Do NOT write a short 2-line summary.

Topic: {topic}
Slides Content:
{slide_summary}

Structure:
1. Strong 1-line hook (no 'I am excited to share').
2. Short paragraph explaining why this matters in real life.
3. 3-4 crisp bullet points (using '→') walking through the key concepts from the slides.
4. Practical takeaway + 1 engaging question.
5. 4-5 relevant hashtags.

Return ONLY the final LinkedIn post text."""
    )
    return getattr(expanded, "content", str(expanded)).strip()


def create_post_with_visual(topic: str, max_slides: int = 5) -> dict:
    """Mentor-style LinkedIn post + unified 1080x1350 carousel slides generate karta hai."""
    target_slides = max(4, min(max_slides, 9))
    llm = get_llm("gemini").with_structured_output(GeneratedLinkedInPost)

    context_snippet = (
        _LECTURE_CONTEXT_CACHE[:5000]
        if _LECTURE_CONTEXT_CACHE
        else "General AI/ML Engineering context."
    )
    draft: GeneratedLinkedInPost = llm.invoke(
        f"""Create a high-value, educational LinkedIn carousel post on the topic below—written as if you are clearly explaining it to a fellow engineer.

STRICT POST DESCRIPTION RULES:
- Must be 200 to 280 words (NEVER write just 2-3 short lines).
- Must directly match the flow of the slides so the reader gets a complete mini-lesson.
- Use clean paragraph breaks, '→' bullets, a practical takeaway, a closing question, and 4-5 hashtags.

STRICT VISUAL SLIDE FLOW RULES:
- Generate EXACTLY {target_slides} slides in a logical teaching sequence:
  * Slide 1: Hook & The Core Problem (layout_type='cards')
  * Slide 2: Step-by-Step Workflow / Architecture (layout_type='pipeline')
  * Slide 3: Deep Dive / Key Mechanics (layout_type='pipeline' or 'cards')
  * Slide 4: Common Mistake vs Best Practice (layout_type='comparison')
  * Remaining Slide(s): Real-World Impact & Key Takeaways (layout_type='cards')
- EVERY slide point MUST follow 'Short Title: Clear explanation' format (12-18 words).
- Pick ONE `style_name` for ALL slides so the entire carousel has one clean, unified color theme.

Topic: {topic}

Reference Context:
{context_snippet}"""
    )

    final_post_text = _ensure_rich_post_text(draft.post_text, topic, draft.slides[:target_slides])
    slides_to_render = draft.slides[:target_slides]
    total = len(slides_to_render)

    visual_paths = []
    for idx, slide in enumerate(slides_to_render, start=1):
        local_path = generate_linkedin_visual(
            title=slide.slide_title,
            subtitle=slide.subtitle,
            key_points=slide.slide_points,
            filename=f"wk_{uuid.uuid4().hex[:6]}_s{idx}.png",
            badge=slide.badge,
            style_name=draft.style_name,  # Same cohesive theme for all slides
            layout_type=slide.layout_type,
            is_animated=False,  # Crisp static 1080x1350 PNGs for clean LinkedIn carousel
            slide_index=idx,
            total_slides=total,
        )
        visual_paths.append(upload_visual_to_cloudinary(local_path))

    return {
        "topic": topic,
        "post_text": final_post_text,
        "visual_paths": visual_paths,
    }
