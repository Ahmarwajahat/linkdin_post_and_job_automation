from pathlib import Path
from pypdf import PdfReader
from pptx import Presentation


def extract_slide_text(file_path: str) -> str:
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"File nahi mili: {file_path}")

    ext = path.suffix.lower()
    text_chunks = []

    if ext == ".pdf":
        reader = PdfReader(str(path))
        for i, page in enumerate(reader.pages, start=1):
            content = page.extract_text() or ""
            if content.strip():
                text_chunks.append(f"--- Slide {i} ---\n{content.strip()}")

    elif ext == ".pptx":
        prs = Presentation(str(path))
        for i, slide in enumerate(prs.slides, start=1):
            slide_texts = [
                shape.text.strip()
                for shape in slide.shapes
                if hasattr(shape, "text") and shape.text.strip()
            ]
            if slide_texts:
                text_chunks.append(f"--- Slide {i} ---\n" + "\n".join(slide_texts))
    else:
        raise ValueError("Sirf .pdf aur .pptx files supported hain.")

    return "\n\n".join(text_chunks)
