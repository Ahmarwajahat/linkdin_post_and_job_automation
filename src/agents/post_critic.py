import os
from dotenv import load_dotenv
from pydantic import BaseModel, Field
from langchain_google_genai import ChatGoogleGenerativeAI

load_dotenv()


class CriticReview(BaseModel):
    score: int = Field(description="Strict quality score from 1 to 10.")
    approved: bool = Field(description="True only if score >= 8, else False.")
    feedback: str = Field(description="Specific actionable feedback to improve the post if score < 8.")


def critique_post(post_text: str, analysis: dict) -> dict:
    llm = ChatGoogleGenerativeAI(
        model="gemini-2.5-flash",
        google_api_key=os.getenv("GEMINI_API_KEY"),
    )
    structured_llm = llm.with_structured_output(CriticReview)

    prompt = f"""
    You are a Strict Technical Content Critic.
    Evaluate this LinkedIn post against the source lecture analysis:
    1. Technical Accuracy (matches the lecture concepts)
    2. Authenticity (zero generic AI clichés like 'delve', 'game-changer', 'excited to share')
    3. Readability (strong hook, clean formatting)

    Approve ONLY if score >= 8.

    Source Analysis: {analysis}
    Draft Post:
    {post_text}
    """

    result: CriticReview = structured_llm.invoke(prompt)
    return result.model_dump()
