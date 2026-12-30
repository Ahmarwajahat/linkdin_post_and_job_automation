import base64
import re
import uuid
import requests

from src.agents.visual_generator import generate_linkedin_visual
from src.agents.weekly_content import GeneratedLinkedInPost, _ensure_rich_post_text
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
    """GitHub repo se detailed mentor-style LinkedIn post + unified 1080x1350 carousel banata hai."""
    target_slides = max(4, min(max_slides, 9))
    repo_info = fetch_github_repo_context(repo_url)

    llm = get_llm("gemini").with_structured_output(GeneratedLinkedInPost)
    draft: GeneratedLinkedInPost = llm.invoke(
        f"""Create a detailed, engaging "What I Built & How It Works" LinkedIn carousel post for this GitHub project—explaining it clearly so other developers immediately understand the architecture and value.

STRICT POST DESCRIPTION RULES:
- Length: 200 to 280 words (NEVER write just 2-3 lines).
- Must directly match the slides below:
  1. Strong 1-line hook about the real problem solved (NO clichés like 'Excited to share').
  2. Short explanation of why you built it.
  3. 3-4 '→' bullet points explaining the architecture, stack, and key engineering decisions.
  4. Result/lesson learned + natural repo link: {repo_info['url']}
  5. Short engaging question + 4-5 relevant hashtags.

STRICT VISUAL SLIDE FLOW RULES:
- Generate EXACTLY {target_slides} slides in a clear storytelling order:
  * Slide 1: The Real Problem & Project Goal (layout_type='cards')
  * Slide 2: End-to-End Architecture Pipeline (layout_type='pipeline')
  * Slide 3: Core Modules & Tech Stack (layout_type='cards')
  * Slide 4: Manual Workflow vs This Automated System (layout_type='comparison')
  * Remaining Slide(s): Key Results & Lessons Learned (layout_type='cards')
- EVERY slide point MUST use 'Short Title: Clear explanation' format (12-18 words).
- Pick ONE `style_name` for ALL slides so every slide shares the exact same cohesive color theme.

Repo Name: {repo_info['name']}
Description: {repo_info['description']}
Primary Language: {repo_info['language']}

README Content:
{repo_info['readme']}"""
    )

    slides_to_render = draft.slides[:target_slides]
    final_post_text = _ensure_rich_post_text(
        draft.post_text, f"GitHub Project: {repo_info['name']} ({repo_info['url']})", slides_to_render
    )
    total = len(slides_to_render)

    visual_paths = []
    for idx, slide in enumerate(slides_to_render, start=1):
        local_path = generate_linkedin_visual(
            title=slide.slide_title,
            subtitle=slide.subtitle,
            key_points=slide.slide_points,
            filename=f"gh_{uuid.uuid4().hex[:6]}_s{idx}.png",
            badge=slide.badge,
            style_name=draft.style_name,  # Same cohesive theme for all slides
            layout_type=slide.layout_type,
            is_animated=False,
            slide_index=idx,
            total_slides=total,
        )
        visual_paths.append(upload_visual_to_cloudinary(local_path))

    return {
        "topic": f"GitHub Project: {repo_info['name']}",
        "post_text": final_post_text,
        "visual_paths": visual_paths,
    }
