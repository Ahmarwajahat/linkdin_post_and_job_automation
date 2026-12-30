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
    """GitHub repo read karke detailed 'What I Built' LinkedIn post + cohesive architecture flow banata hai."""
    target_slides = max(4, min(max_slides, 9))
    repo_info = fetch_github_repo_context(repo_url)

    llm = get_llm("gemini").with_structured_output(GeneratedLinkedInPost)
    draft: GeneratedLinkedInPost = llm.invoke(
        f"""Write a detailed, authentic "What I Built" LinkedIn post for an AI/ML Engineer showcasing their GitHub project.

STRICT POST REQUIREMENTS:
- Length: 180 to 280 words (substantive, engaging engineering storytelling—NOT a brief summary).
- Structure with clean spacing:
  1. Sharp 1-line hook focused on the real problem solved (NO clichés like "I'm excited to share").
  2. Why I built it (2-3 lines).
  3. How it works: 3-4 crisp technical bullet points covering architecture, stack, and design choices.
  4. Real-world result/lesson learned + natural repo link: {repo_info['url']}
  5. Short engaging question for fellow builders + 4-5 hashtags.

STRICT VISUAL SLIDE FLOW REQUIREMENTS:
- Generate EXACTLY {target_slides} slides in a clean, logical flow:
  * Slide 1: Problem & Project Overview (layout_type='cards', is_animated=False)
  * Slide 2 & 3: System Architecture & Data Pipeline (layout_type='pipeline', format points as 'Component: Role', is_animated=True)
  * Slide 4: Manual Approach vs This System (layout_type='comparison', is_animated=False)
  * Remaining Slide(s): Tech Stack, Results & Takeaways (layout_type='cards', is_animated=False)
- Pick ONE `style_name` for the ENTIRE post so all slides share the exact same color palette and look like a cohesive carousel.
- Never use the word 'ANIMATED' in any badge.

Repo Name: {repo_info['name']}
Description: {repo_info['description']}
Primary Language: {repo_info['language']}

README Content:
{repo_info['readme']}"""
    )

    visual_paths = []
    for idx, slide in enumerate(draft.slides[:target_slides], start=1):
        local_path = generate_linkedin_visual(
            title=f"{idx}. {slide.slide_title}",
            key_points=slide.slide_points,
            filename=f"gh_{uuid.uuid4().hex[:6]}_s{idx}.png",
            badge=slide.badge,
            style_name=draft.style_name,  # Poore post ke liye ek hi cohesive theme
            layout_type=slide.layout_type,
            is_animated=slide.is_animated,
        )
        visual_paths.append(upload_visual_to_cloudinary(local_path))

    return {
        "topic": f"GitHub Project: {repo_info['name']}",
        "post_text": draft.post_text,
        "visual_paths": visual_paths,
    }
