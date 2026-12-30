import os
from pathlib import Path
import requests
from dotenv import load_dotenv
from mcp.server.mcpserver import MCPServer

load_dotenv()
mcp = MCPServer("LinkedInMCP")


def _get_person_urn(access_token: str) -> str:
    """Agar .env mein URN na ho to LinkedIn userinfo API se automatically fetch karta hai."""
    urn = os.getenv("LINKEDIN_PERSON_URN")
    if urn:
        return urn if urn.startswith("urn:li:person:") else f"urn:li:person:{urn}"

    res = requests.get(
        "https://api.linkedin.com/v2/userinfo",
        headers={"Authorization": f"Bearer {access_token}"},
        timeout=15,
    )
    res.raise_for_status()
    sub = res.json().get("sub")
    if not sub:
        raise ValueError("LinkedIn userinfo se 'sub' (person ID) nahi mili.")
    return f"urn:li:person:{sub}"


def _upload_image_to_linkedin(image_source: str, access_token: str, person_urn: str) -> str:
    """Local path ya Cloudinary HTTPS URL ko LinkedIn Assets API par upload karta hai."""
    headers = {
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "application/json",
        "X-Restli-Protocol-Version": "2.0.0",
    }
    register_payload = {
        "registerUploadRequest": {
            "recipes": ["urn:li:digitalmediaRecipe:feedshare-image"],
            "owner": person_urn,
            "serviceRelationships": [
                {
                    "relationshipType": "OWNER",
                    "identifier": "urn:li:userGeneratedContent",
                }
            ],
        }
    }
    reg_res = requests.post(
        "https://api.linkedin.com/v2/assets?action=registerUpload",
        headers=headers,
        json=register_payload,
        timeout=30,
    )
    reg_res.raise_for_status()
    reg_data = reg_res.json()["value"]
    upload_url = reg_data["uploadMechanism"]["com.linkedin.digitalmedia.uploading.MediaUploadHttpRequest"]["uploadUrl"]
    asset_urn = reg_data["asset"]

    if image_source.startswith(("http://", "https://")):
        img_res = requests.get(image_source, timeout=30)
        img_res.raise_for_status()
        image_bytes = img_res.content
    else:
        with open(image_source, "rb") as f:
            image_bytes = f.read()

    put_res = requests.put(
        upload_url,
        data=image_bytes,
        headers={"Authorization": f"Bearer {access_token}"},
        timeout=60,
    )
    put_res.raise_for_status()
    return asset_urn


@mcp.tool()
def publish_linkedin_post(post_text: str, image_paths: list[str] | None = None) -> str:
    """LinkedIn par text + 1 ya multiple images (local ya Cloudinary URL) publish karta hai."""
    access_token = os.getenv("LINKEDIN_ACCESS_TOKEN")
    if not access_token:
        raise ValueError("LINKEDIN_ACCESS_TOKEN .env mein missing hai.")

    person_urn = _get_person_urn(access_token)

    asset_urns = []
    for src in (image_paths or []):
        if src and (src.startswith(("http://", "https://")) or Path(src).exists()):
            asset_urns.append(_upload_image_to_linkedin(src, access_token, person_urn))

    share_content = {
        "shareCommentary": {"text": post_text},
        "shareMediaCategory": "IMAGE" if asset_urns else "NONE",
    }
    if asset_urns:
        share_content["media"] = [
            {"status": "READY", "media": urn} for urn in asset_urns
        ]

    payload = {
        "author": person_urn,
        "lifecycleState": "PUBLISHED",
        "specificContent": {"com.linkedin.ugc.ShareContent": share_content},
        "visibility": {"com.linkedin.ugc.MemberNetworkVisibility": "PUBLIC"},
    }

    res = requests.post(
        "https://api.linkedin.com/v2/ugcPosts",
        headers={
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json",
            "X-Restli-Protocol-Version": "2.0.0",
        },
        json=payload,
        timeout=30,
    )
    res.raise_for_status()
    return f"Published to LinkedIn with {len(asset_urns)} image(s)!"


if __name__ == "__main__":
    mcp.run()
