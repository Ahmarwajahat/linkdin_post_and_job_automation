import os
from dotenv import load_dotenv
from pydantic import BaseModel, Field
from langchain_google_genai import ChatGoogleGenerativeAI

load_dotenv()


class SlideAnalysis(BaseModel):
    topic_title: str = Field(description="Main technical topic of the lecture slides.")
    core_concepts: list[str] = Field(description="3 to 5 key technical concepts covered.")
    practical_takeaway: str = Field(description="How this concept applies in real-world AI/Tech.")


def analyze_slides(slide_text: str) -> dict:
    llm = ChatGoogleGenerativeAI(
        model="gemini-2.5-flash",
        google_api_key=os.getenv("GEMINI_API_KEY"),
    )
    structured_llm = llm.with_structured_output(SlideAnalysis)

    prompt = f"""
    You are a Technical Slide Analyzer Agent for a BS Artificial Intelligence student.
    Extract the core technical concepts and real-world takeaway from these lecture slides.

    Slides Content:
    {slide_text[:12000]}
    """
    result: SlideAnalysis = structured_llm.invoke(prompt)
    return result.model_dump()
