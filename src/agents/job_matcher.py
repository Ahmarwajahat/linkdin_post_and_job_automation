import json
from pathlib import Path
from pydantic import BaseModel, Field
from src.utils.config import get_llm


class JobMatchResult(BaseModel):
    match_score: int = Field(description="0 to 100 compatibility score between user profile and job.")
    recruiter_email: str | None = Field(default=None, description="Recruiter email address if present in the post, else None.")
    matching_skills: list[str] = Field(description="Skills from user profile that match the job.")
    missing_skills: list[str] = Field(description="Skills required by the job that the user is missing (skill gap).")
    verdict: str = Field(description="Short 2-sentence explanation of why this score was given.")


def load_user_profile() -> dict:
    profile_path = Path("data/user_profile.json")
    return json.loads(profile_path.read_text(encoding="utf-8"))


def evaluate_job_match(post_text: str, category: str = "TECH_JOB") -> dict:
    profile = load_user_profile()
    llm = get_llm("groq_heavy")
    structured_llm = llm.with_structured_output(JobMatchResult)

    prompt = f"""
    You are a strict Career & CV Matching Agent.
    Compare the following {category} post against the candidate's profile.
    Be realistic and strict with the match_score (0-100).
    Also extract any email address mentioned in the post for applying.

    Candidate Profile:
    {json.dumps(profile, indent=2)}

    Job Post:
    {post_text}
    """

    result: JobMatchResult = structured_llm.invoke(prompt)
    return result.model_dump()
