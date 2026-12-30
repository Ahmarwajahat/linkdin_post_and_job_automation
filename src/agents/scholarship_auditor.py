import json
import os
from typing import Literal
from pathlib import Path
from dotenv import load_dotenv
from pydantic import BaseModel, Field
from langchain_google_genai import ChatGoogleGenerativeAI

load_dotenv()


class ScholarshipAudit(BaseModel):
    scholarship_name: str = Field(description="Name of the scholarship or program.")
    country: str = Field(description="Host country or region.")
    degree_level: str = Field(description="Target degree (BS, MS, PhD, Exchange).")
    funding_type: str = Field(description="Fully Funded, Partial, or Unspecified.")
    deadline: str = Field(description="Application deadline if mentioned, else 'Not specified'.")
    eligibility_status: Literal["ELIGIBLE", "ACTION_NEEDED", "NOT_ELIGIBLE"] = Field(
        description="Strict verdict comparing criteria against user_profile.json."
    )
    gap_analysis: list[str] = Field(
        description="Missing requirements or action items (e.g., 'IELTS required', 'CGPA below 3.7')."
    )
    summary: str = Field(description="2-sentence actionable summary for the student.")


def audit_scholarship(post_text: str) -> dict:
    profile = json.loads(Path("data/user_profile.json").read_text(encoding="utf-8"))
    llm = ChatGoogleGenerativeAI(
        model="gemini-2.5-flash",
        google_api_key=os.getenv("GEMINI_API_KEY"),
    )
    structured_llm = llm.with_structured_output(ScholarshipAudit)

    prompt = f"""
    You are a strict International Scholarship Eligibility Auditor.
    Extract all criteria from the scholarship post and compare them strictly against the student's profile.
    Rules:
    - ELIGIBLE: Degree, CGPA, and key requirements match.
    - ACTION_NEEDED: Degree and CGPA match, but student needs something achievable (e.g., IELTS, SOP, or is currently in 6th semester preparing for MS).
    - NOT_ELIGIBLE: Hard mismatch (e.g., PhD-only when student is BS, or CGPA below minimum).

    Student Profile:
    {json.dumps(profile, indent=2)}

    Scholarship Post:
    {post_text}
    """

    result: ScholarshipAudit = structured_llm.invoke(prompt)
    return result.model_dump()
