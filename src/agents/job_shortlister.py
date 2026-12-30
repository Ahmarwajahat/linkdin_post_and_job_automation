from typing import Literal
from pydantic import BaseModel, Field
from src.agents.cv_ingestor import load_cag_profile
from src.utils.config import get_llm


class OpportunityFilterResult(BaseModel):
    is_match: bool = Field(
        description="True if relevant to candidate's AI/ML/Python/Full-Stack/Cybersecurity field, level, or eligible scholarship."
    )
    match_score: int = Field(description="0 to 100 relevance score based on candidate profile.")
    opportunity_type: Literal["Job", "Remote Job", "Internship", "Scholarship", "Other"] = Field(
        description="Category of the opportunity."
    )
    role_title: str = Field(description="Short title of the job or scholarship.")
    reason: str = Field(description="1-line reason for the score.")


class OpportunityDeepDive(BaseModel):
    required_items: list[str] = Field(description="Exact documents, skills, or criteria required to apply.")
    where_to_get_them: list[str] = Field(
        description="Actionable guide for each requirement explaining where the student can get it (e.g., University Portal, HEC, GitHub, Coursera, Advisor, etc.)."
    )
    cv_only_application: bool = Field(
        description="True if the user can apply immediately with just their CV and an email (no extra transcripts/forms needed)."
    )
    ats_keywords: list[str] = Field(
        description="Top 6-8 exact ATS keywords from the job description to include in the CV."
    )
    tailored_summary: str = Field(
        description="A 2-3 line ATS-optimized professional summary tailored to this specific role."
    )
    tailored_cv_bullets: list[str] = Field(
        description="3-4 rewritten project/experience bullets from the candidate's CV aligned with the job's ATS keywords."
    )
    cv_highlights: list[str] = Field(description="3-4 strongest points from candidate's CV to emphasize.")
    skill_gaps: list[str] = Field(description="2-3 gaps or topics to brush up on.")
    interview_questions: list[str] = Field(description="4-5 likely technical or scholarship interview questions.")
    recruiter_email: str = Field(description="Extracted email address to apply to, or empty string if not found.")
    email_subject: str = Field(description="Sharp, tailored application email subject line.")
    email_body: str = Field(description="Concise, professional application email tailored to the requirements.")


class FollowUpDraft(BaseModel):
    subject: str = Field(description="Polite follow-up subject line.")
    body: str = Field(description="Short, confident 4-5 line follow-up email referencing the earlier application.")


def shortlist_jobs_batch(notifications: list[dict], threshold: int = 65) -> tuple[list[dict], list[dict]]:
    """Jobs, Remote Jobs, Internships, aur Scholarships ko threshold ke hisaab se filter karta hai."""
    cag = load_cag_profile()
    if not cag:
        raise ValueError("CV profile load nahi hai. Pehle sidebar se apni CV upload karein.")

    # Gemini use kiya hai taake Groq 429 rate-limit delays na aayein
    llm = get_llm("gemini").with_structured_output(OpportunityFilterResult)
    shortlisted, rejected = [], []

    for item in notifications:
        prompt = f"""Evaluate this email notification against the candidate profile.
Include: AI/ML/Data/Python/Full-Stack/Cybersecurity Jobs, Remote Jobs, Internships, AND relevant BS/MS/Tech Scholarships.
Reject: Unrelated fields (Data Entry, Call Center, Sales, Video Editing) or Senior roles requiring 3+ years experience.

Candidate Profile:
{cag}

Email Subject: {item.get('subject', '')}
Email Content:
{item.get('content', '')[:2500]}"""

        try:
            res: OpportunityFilterResult = llm.invoke(prompt)
            enriched = {
                **item,
                "match_score": res.match_score,
                "opportunity_type": res.opportunity_type,
                "role_title": res.role_title,
                "reason": res.reason,
            }
            if res.is_match and res.match_score >= threshold:
                shortlisted.append(enriched)
            else:
                rejected.append(enriched)
        except Exception as e:
            rejected.append(
                {
                    **item,
                    "match_score": 0,
                    "opportunity_type": "Other",
                    "role_title": item.get("subject", "Unknown"),
                    "reason": f"Filter error: {e}",
                }
            )

    shortlisted.sort(key=lambda x: x["match_score"], reverse=True)
    return shortlisted, rejected


def generate_job_prep_and_draft(opportunity_content: str) -> dict:
    """Requirements, 'Kahan se Milega' guide, ATS CV Tailoring, CV-only check, interview prep, aur tailored email draft banata hai."""
    cag = load_cag_profile() or {}
    llm = get_llm("gemini").with_structured_output(OpportunityDeepDive)

    prompt = f"""Analyze this Job / Remote Job / Scholarship notification for the candidate.
1. List every required document/skill.
2. For each requirement, explain clearly WHERE the candidate can get it (e.g., university admin/portal, GitHub repo, free cert, professor recommendation).
3. Determine if this is a CV-only email application (`cv_only_application = True`).
4. Extract top ATS keywords and rewrite a tailored professional summary + 3-4 CV project bullets aligned with this role.
5. Draft a tailored application email and likely interview questions.

Candidate Profile:
{cag}

Opportunity Details:
{opportunity_content[:4000]}"""

    res: OpportunityDeepDive = llm.invoke(prompt)
    return res.model_dump()


def generate_followup_email(role_title: str, applied_date: str) -> dict:
    """5-7 din baad reply na aane par polite follow-up email draft karta hai."""
    cag = load_cag_profile() or {}
    llm = get_llm("gemini").with_structured_output(FollowUpDraft)
    res: FollowUpDraft = llm.invoke(
        f"""Write a short, polite, non-pushy follow-up email for an application submitted on {applied_date}.
Role: {role_title}
Candidate Name: {cag.get('candidate_name', 'Applicant')}
Core Domain: {cag.get('core_domain', 'AI/ML')}"""
    )
    return res.model_dump()
