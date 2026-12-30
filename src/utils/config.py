import os
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_groq import ChatGroq

load_dotenv()


def get_llm(provider: str = "gemini"):
    """
    Central LLM Factory:
    - 'groq_fast': Gatekeeper routing (openai/gpt-oss-20b)
    - 'groq_heavy': Job Matcher & Cold Email Drafter (openai/gpt-oss-120b)
    - 'gemini': Slides, Critic Loop & Scholarship Auditor (gemini-2.5-flash)
    """
    if provider == "groq_fast":
        return ChatGroq(
            model="openai/gpt-oss-20b",
            api_key=os.getenv("GROQ_API_KEY"),
            temperature=0,
        )
    elif provider == "groq_heavy":
        return ChatGroq(
            model="openai/gpt-oss-120b",
            api_key=os.getenv("GROQ_API_KEY"),
            temperature=0.2,
        )
    else:
        return ChatGoogleGenerativeAI(
            model="gemini-2.5-flash",
            google_api_key=os.getenv("GEMINI_API_KEY"),
        )
