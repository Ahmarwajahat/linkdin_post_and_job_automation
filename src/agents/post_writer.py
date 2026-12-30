import json
import os
from dotenv import load_dotenv
from pydantic import BaseModel, Field
from langchain_google_genai import ChatGoogleGenerativeAI

load_dotenv()


class LinkedInPostDraft(BaseModel):
    post_text: str = Field(description="Engaging, human-like technical LinkedIn post (120-200 words) with 3-4 relevant hashtags.")


def write_linkedin_post(
    analysis: dict,
    tone: str = "Technical Deep-Dive",
    critic_feedback: str | None = None,
) -> dict:
    llm = ChatGoogleGenerativeAI(
        model="gemini-2.5-flash",
        google_api_key=os.getenv("GEMINI_API_KEY"),
    )
    structured_llm = llm.with_structured_output(LinkedInPostDraft)

    feedback_section = ""
    if critic_feedback:
        feedback_section = f"\nCRITICAL: Rewrite the post fixing this feedback from the Critic Agent:\n{critic_feedback}\n"

    prompt = f"""
    You are a Personal Branding Writer for an AI student sharing daily university learnings on LinkedIn.
    Tone: {tone}
    Rules:
    - Start with a sharp hook (no clichés like "Excited to share" or "In today's fast-paced world").
    - Keep paragraphs short (1-2 lines) for LinkedIn readability.
    - Stay technically accurate and authentic.
    {feedback_section}
    Lecture Analysis:
    {json.dumps(analysis, indent=2)}
    """

    result: LinkedInPostDraft = structured_llm.invoke(prompt)
    return result.model_dump()
