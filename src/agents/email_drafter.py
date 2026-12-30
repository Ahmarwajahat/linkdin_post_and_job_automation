import json
from pathlib import Path
from pydantic import BaseModel, Field
from src.utils.config import get_llm


class ColdEmailDraft(BaseModel):
    to_email: str = Field(description="Recipient email address, or 'MANUAL_INPUT_REQUIRED' if not found.")
    subject: str = Field(description="Crisp, professional email subject line.")
    body: str = Field(description="Tailored, concise cold email body (under 150 words, no generic fluff).")


def draft_cold_email(post_text: str, match_data: dict) -> dict:
    profile = json.loads(Path("data/user_profile.json").read_text(encoding="utf-8"))
    llm = get_llm("groq_heavy")
    structured_llm = llm.with_structured_output(ColdEmailDraft)

    prompt = f"""
    You are an expert Career Coach drafting a tailored cold email for a job application.
    Write a sharp, natural, non-robotic email (max 150 words) highlighting the candidate's matching skills.

    Candidate Profile:
    {json.dumps(profile, indent=2)}

    Job Post:
    {post_text}

    Match Analysis:
    {json.dumps(match_data, indent=2)}
    """

    result: ColdEmailDraft = structured_llm.invoke(prompt)
    return result.model_dump()
