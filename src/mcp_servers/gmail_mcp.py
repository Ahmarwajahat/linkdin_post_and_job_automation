import base64
import json
import os
from email import encoders
from email.mime.base import MIMEBase
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

SCOPES = [
    "https://www.googleapis.com/auth/gmail.readonly",
    "https://www.googleapis.com/auth/gmail.send",
]


def _get_gmail_service():
    """لوکل token.json یا کلاؤڈ GMAIL_TOKEN_JSON سے Gmail API سروس لوڈ کرتا ہے۔"""
    creds = None

    if os.path.exists("token.json"):
        creds = Credentials.from_authorized_user_file("token.json", SCOPES)
    elif os.getenv("GMAIL_TOKEN_JSON"):
        try:
            token_data = json.loads(os.getenv("GMAIL_TOKEN_JSON"))
            creds = Credentials.from_authorized_user_info(token_data, SCOPES)
        except (json.JSONDecodeError, ValueError, KeyError) as exc:
            raise RuntimeError(
                "Invalid GMAIL_TOKEN_JSON environment variable. "
                "Please provide valid Gmail OAuth credentials JSON."
            ) from exc

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
            # صرف لوکل موڈ میں token.json اپڈیٹ کریں
            if not os.getenv("IS_CLOUD"):
                with open("token.json", "w") as token:
                    token.write(creds.to_json())
        else:
            if os.getenv("IS_CLOUD"):
                raise RuntimeError(
                    "Cloud پر Gmail Token موجود نہیں یا ایکسپائر ہو گیا ہے۔ "
                    "Streamlit Secrets میں GMAIL_TOKEN_JSON اپڈیٹ کریں۔"
                )
            flow = InstalledAppFlow.from_client_secrets_file("credentials.json", SCOPES)
            creds = flow.run_local_server(port=0)
            with open("token.json", "w") as token:
                token.write(creds.to_json())

    return build("gmail", "v1", credentials=creds)


def _extract_body(payload: dict) -> str:
    if "parts" in payload:
        for part in payload["parts"]:
            if part.get("mimeType") == "text/plain" and part.get("body", {}).get("data"):
                return base64.urlsafe_b64decode(part["body"]["data"]).decode("utf-8", errors="ignore")
        for part in payload["parts"]:
            text = _extract_body(part)
            if text:
                return text
    elif payload.get("body", {}).get("data"):
        return base64.urlsafe_b64decode(payload["body"]["data"]).decode("utf-8", errors="ignore")
    return ""


def fetch_daily_job_notifications(days: int = 3, max_emails: int = 15) -> list[dict]:
    """گزشتہ N دنوں کی Jobs, Remote Roles اور Scholarships کی ای میلز فیچ کرتا ہے۔"""
    service = _get_gmail_service()
    query = (
        f"newer_than:{days}d "
        "(job OR internship OR remote OR hiring OR scholarship OR fellowship OR linkedin OR indeed OR opportunity)"
    )
    results = service.users().messages().list(userId="me", q=query, maxResults=max_emails).execute()
    messages = results.get("messages", [])

    notifications = []
    for msg in messages:
        detail = service.users().messages().get(userId="me", id=msg["id"], format="full").execute()
        headers = detail.get("payload", {}).get("headers", [])
        subject = next((h["value"] for h in headers if h["name"].lower() == "subject"), "No Subject")
        sender = next((h["value"] for h in headers if h["name"].lower() == "from"), "Unknown")
        body = _extract_body(detail.get("payload", {})) or detail.get("snippet", "")

        notifications.append(
            {
                "id": msg["id"],
                "subject": subject,
                "sender": sender,
                "content": f"From: {sender}\nSubject: {subject}\n\n{body[:3000]}",
            }
        )
    return notifications


def send_application_with_cv(to_email: str, subject: str, body: str, cv_path: str = "data/cv.pdf") -> str:
    """CV اٹیچ کر کے Gmail MCP کے ذریعے ایپلیکیشن یا فالو اپ ای میل بھیجتا ہے۔"""
    service = _get_gmail_service()

    message = MIMEMultipart()
    message["to"] = to_email
    message["subject"] = subject
    message.attach(MIMEText(body, "plain"))

    cv_file = Path(cv_path)
    if cv_file.exists():
        with open(cv_file, "rb") as f:
            part = MIMEBase("application", "pdf")
            part.set_payload(f.read())
        encoders.encode_base64(part)
        part.add_header("Content-Disposition", f'attachment; filename="{cv_file.name}"')
        message.attach(part)

    raw_message = base64.urlsafe_b64encode(message.as_bytes()).decode("utf-8")
    service.users().messages().send(userId="me", body={"raw": raw_message}).execute()
    return f"✅ Email successfully sent to {to_email}!"
