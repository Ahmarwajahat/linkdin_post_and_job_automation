import os
from pathlib import Path
import cloudinary
import cloudinary.uploader
from dotenv import load_dotenv

load_dotenv()

cloudinary.config(
    cloud_name=os.getenv("CLOUDINARY_CLOUD_NAME"),
    api_key=os.getenv("CLOUDINARY_API_KEY"),
    api_secret=os.getenv("CLOUDINARY_API_SECRET"),
    secure=True,
)


def upload_visual_to_cloudinary(local_path: str | Path, folder: str = "ccp_linkedin_visuals") -> str:
    """Local PNG ko Cloudinary par upload karke secure HTTPS URL return karta hai."""
    path = Path(local_path)
    if not path.exists():
        raise FileNotFoundError(f"Image not found: {path}")

    res = cloudinary.uploader.upload(
        str(path),
        folder=folder,
        resource_type="image",
    )
    return res["secure_url"]
