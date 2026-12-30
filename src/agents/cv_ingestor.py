import json
from pathlib import Path
from pypdf import PdfReader
from pydantic import BaseModel, Field
from src.db.vector_store import get_vector_store
from src.utils.config import get_llm

import base64
from langchain_core.messages import HumanMessage


CV_COLLECTION = "user_cv"
KAG_CACHE_PATH = Path("data/cv_kag_cache.json")
SAVED_CV_PDF = Path("data/cv.pdf")


class CVKnowledgeProfile(BaseModel):
    candidate_name: str = Field(description="Full name of candidate.")
    core_domain: str = Field(description="Primary field, e.g., Artificial Intelligence / Machine Learning / Python.")
    experience_level: str = Field(description="e.g., Student / Intern / Junior (0-1 years).")
    target_roles: list[str] = Field(description="5-7 exact job roles the candidate is qualified for.")
    excluded_domains: list[str] = Field(description="Unrelated domains to reject, e.g., Digital Marketing, Sales, WordPress, Senior 4+ yrs.")
    technical_skills: list[str] = Field(description="Normalized list of technical skills.")
    knowledge_triples: list[str] = Field(
        description="KAG facts in 'Entity -> Relation -> Value' format, e.g. 'Ahmar -> interned_at -> Rohi Technologies (AI & Full Stack)'."
    )
    short_summary: str = Field(description="Crisp 2-3 sentence summary for CAG prompt injection.")


def _extract_pdf_text(pdf_path: str | Path) -> str:
    pdf_path = Path(pdf_path)
    reader = PdfReader(str(pdf_path))
    pages = [page.extract_text() or "" for page in reader.pages]
    text = "\n".join(pages).strip()
    if text:
        return text

    # Fallback: Scanned / Image-based PDF ke liye Gemini Multimodal OCR
    pdf_b64 = base64.b64encode(pdf_path.read_bytes()).decode("utf-8")
    llm = get_llm("gemini")
    msg = HumanMessage(
        content=[
            {"type": "text", "text": "Extract all text from this CV PDF accurately. Return plain text only."},
            {"type": "media", "mime_type": "application/pdf", "data": pdf_b64},
        ]
    )
    res = llm.invoke([msg])
    return res.text.strip()



def _chunk_text(text: str, chunk_size: int = 450, overlap: int = 80) -> list[str]:
    words = text.split()
    chunks = []
    start = 0
    while start < len(words):
        chunk = " ".join(words[start : start + chunk_size])
        chunks.append(chunk)
        start += chunk_size - overlap
    return chunks


def ingest_cv_pdf(pdf_path: str | Path) -> dict:
    """
    1. PDF text extract karta hai
    2. ChromaDB ('user_cv') mein vector chunks save karta hai
    3. KAG/CAG structured profile extract karke data/cv_kag_cache.json mein cache karta hai
    """
    raw_text = _extract_pdf_text(pdf_path)
    if not raw_text:
        raise ValueError("PDF se text extract nahi ho saka.")

    # 1. Vector DB Ingestion (ChromaDB)
    vs = get_vector_store()
    vs.clear_collection(CV_COLLECTION)
    chunks = _chunk_text(raw_text)
    vs.upsert_texts(
        collection_name=CV_COLLECTION,
        texts=chunks,
        metadatas=[{"source": "cv.pdf", "chunk_index": i} for i in range(len(chunks))],
        ids=[f"cv_chunk_{i}" for i in range(len(chunks))],
    )

    # 2. KAG + CAG Structured Extraction
    llm = get_llm("groq_heavy").with_structured_output(CVKnowledgeProfile)
    profile: CVKnowledgeProfile = llm.invoke(
        f"""Extract a strict Knowledge-Augmented Profile (KAG) from this CV.
Be realistic about experience_level (do not inflate intern experience to senior).

CV TEXT:
{raw_text}"""
    )

    profile_dict = profile.model_dump()
    KAG_CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)
    KAG_CACHE_PATH.write_text(json.dumps(profile_dict, indent=2), encoding="utf-8")

    return {
        "chunks_indexed": len(chunks),
        "kag_profile": profile_dict,
    }


def load_cag_profile() -> dict:
    """Zero-latency CAG cache loader."""
    if KAG_CACHE_PATH.exists():
        return json.loads(KAG_CACHE_PATH.read_text(encoding="utf-8"))
    return {}


def retrieve_cv_for_job(job_text: str, top_k: int = 3) -> dict:
    """Hybrid Retrieval: CAG (cached KAG profile) + ChromaDB Vector Match."""
    vs = get_vector_store()
    matched_chunks = vs.query(CV_COLLECTION, job_text, top_k=top_k)
    return {
        "cag_profile": load_cag_profile(),
        "vector_matches": matched_chunks,
    }
