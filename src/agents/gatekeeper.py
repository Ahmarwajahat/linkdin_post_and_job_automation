from typing import Literal
from pydantic import BaseModel, Field
from src.db.database import is_duplicate, log_post
from src.utils.config import get_llm


class GatekeeperDecision(BaseModel):
    category: Literal["TECH_JOB", "TEACHING_JOB", "SCHOLARSHIP", "IRRELEVANT"] = Field(
        description="Strict classification of the LinkedIn post."
    )
    reasoning: str = Field(description="Short 1-sentence reason for this classification.")


def classify_post(post_text: str) -> dict:
    if is_duplicate(post_text):
        return {"status": "skipped", "category": "DUPLICATE", "reasoning": "Post pehle process ho chuki hai."}

    llm = get_llm("groq_fast")
    structured_llm = llm.with_structured_output(GatekeeperDecision)

    prompt = f"""
    You are a strict Gatekeeper Agent for an AI student's career system.
    Classify the following LinkedIn post into EXACTLY ONE category:
    - TECH_JOB: Hiring for AI, ML, Python, Software, Web, or Data internships/jobs.
    - TEACHING_JOB: Hiring for Math/CS/AI teachers, tutors, lecturers, or TAs.
    - SCHOLARSHIP: International or local fully/partially funded scholarships, fellowships, or exchange programs.
    - IRRELEVANT: Motivational quotes, memes, general tech news, or unrelated jobs (e.g., sales, HR, civil engineering).

    Post:
    {post_text}
    """

    result: GatekeeperDecision = structured_llm.invoke(prompt)
    log_post(post_text, result.category)

    return {
        "status": "processed",
        "category": result.category,
        "reasoning": result.reasoning,
    }
