import base64
import re
import uuid
import requests

from src.agents.visual_generator import generate_linkedin_visual
from src.agents.weekly_content import GeneratedLinkedInPost
from src.utils.cloud_media import upload_visual_to_cloudinary
from src.utils.config import get_llm


def _parse_github_url(repo_url: str) -> tuple[str, str]:
    cleaned = repo_url.strip().rstrip("/").removesuffix(".git")
    match = re.search(r"github\.com/([^/]+)/([^/]+)", cleaned)
    if not match:
        raise ValueError("Valid GitHub repo URL dein (e.g., https://github.com/username/repo).")
    return match.group(1), match.group(2)


def fetch_github_repo_context(repo_url: str) -> dict:
    owner, repo = _parse_github_url(repo_url)
    meta_res = requests.get(f"https://api.github.com/repos/{owner}/{repo}", timeout=15)
    meta_res.raise_for_status()
    meta = meta_res.json()

    readme_text = ""
    readme_res = requests.get(f"https://api.github.com/repos/{owner}/{repo}/readme", timeout=15)
    if readme_res.status_code == 200:
        content_b64 = readme_res.json().get("content", "")
        readme_text = base64.b64decode(content_b64).decode("utf-8", errors="ignore")

    return {
        "name": meta.get("name", repo),
        "description": meta.get("description") or "",
        "language": meta.get("language") or "Python",
        "url": meta.get("html_url", repo_url),
        "readme": readme_text[:8000],
    }


def create_post_from_github_repo(repo_url: str, max_slides: int = 5) -> dict:
    """GitHub repo read karke 'What I Built' technical LinkedIn post + dynamic diagrams/visuals banata hai."""
    safe_limit = min(max_slides, 9)
    repo_info = fetch_github_repo_context(repo_url)

    llm = get_llm("gemini").with_structured_output(GeneratedLinkedInPost)
    draft: GeneratedLinkedInPost = llm.invoke(
        f"""Write a high-impact, authentic "What I Built" LinkedIn post for an AI/ML Engineer showcasing their GitHub project.
- Start with a sharp 1-line hook (problem solved, no cliché "I'm excited to share").
- Highlight architecture, tech stack, and real-world impact.
- Include the repo link naturally: {repo_info['url']}
- Design between 2 and {safe_limit} visual slides.
- For each slide, intelligently choose:
  * `layout_type`: use 'pipeline' for system architecture/data flow (format points as 'Component: Role'), 'comparison' for Problem vs Solution, and 'cards' for key features/results.
  * `style_name`: choose from the 8 designer palettes for high visual contrast.
  * `is_animated`: True for architecture/workflow pipelines, False for static slides.
  * `badge`: crisp 2-3 word label (NEVER include 'ANIMATED').

Repo Name: {repo_info['name']}
Description: {repo_info['description']}
Primary Language: {repo_info['language']}

README Content:
{repo_info['readme']}"""
    )

    visual_paths = []
    for idx, slide in enumerate(draft.slides[:safe_limit], start=1):
        local_path = generate_linkedin_visual(
            title=f"{idx}. {slide.slide_title}",
            key_points=slide.slide_points,
            filename=f"gh_{uuid.uuid4().hex[:6]}_s{idx}.png",
            badge=slide.badge,
            style_name=slide.style_name,
            layout_type=slide.layout_type,
            is_animated=slide.is_animated,
        )
        visual_paths.append(upload_visual_to_cloudinary(local_path))

    return {
        "topic": f"GitHub Project: {repo_info['name']}",
        "post_text": draft.post_text,
        "visual_paths": visual_paths,
    }
