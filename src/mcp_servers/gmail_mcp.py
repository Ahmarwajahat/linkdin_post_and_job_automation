import os
import smtplib
from email.message import EmailMessage
from dotenv import load_dotenv
from mcp.server.mcpserver import MCPServer

import imaplib
import email
import re
from datetime import datetime, timedelta
from email.header import decode_header

from pathlib import Path
from email.mime.application import MIMEApplication
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText


load_dotenv()

mcp = MCPServer("gmail-mcp")

GMAIL_ADDRESS = os.getenv("GMAIL_ADDRESS")
GMAIL_APP_PASSWORD = os.getenv("GMAIL_APP_PASSWORD")


def _check_creds():
    if not GMAIL_ADDRESS or not GMAIL_APP_PASSWORD:
        raise ValueError("GMAIL_ADDRESS ya GMAIL_APP_PASSWORD .env file mein missing hai.")


@mcp.tool()
def verify_gmail_connection() -> dict:
    """
    Gmail SMTP server ke saath login verify karta hai bina koi email bheje.
    """
    try:
        _check_creds()
        with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=15) as server:
            server.login(GMAIL_ADDRESS, GMAIL_APP_PASSWORD)
        return {
            "status": "success",
            "message": f"Gmail ({GMAIL_ADDRESS}) successfully connected!",
        }
    except Exception as e:
        return {"status": "error", "message": str(e)}


@mcp.tool()
def send_email(to_email: str, subject: str, body: str) -> dict:
    """
    Approved cold email ko connected Gmail account se send karta hai.
    """
    try:
        _check_creds()
        msg = EmailMessage()
        msg["From"] = GMAIL_ADDRESS
        msg["To"] = to_email
        msg["Subject"] = subject
        msg.set_content(body)

        with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=15) as server:
            server.login(GMAIL_ADDRESS, GMAIL_APP_PASSWORD)
            server.send_message(msg)

        return {
            "status": "success",
            "message": f"Email successfully sent to {to_email}!",
        }
    except Exception as e:
        return {"status": "error", "message": str(e)}

def _clean_html(raw_html: str) -> str:
    text = re.sub(r"<(script|style).*?>.*?</\1>", "", raw_html, flags=re.S | re.I)
    text = re.sub(r"<[^>]+>", " ", text)
    return re.sub(r"\s+", " ", text).strip()

@mcp.tool()
def send_application_with_cv(
    to_email: str,
    subject: str,
    body: str,
    cv_path: str = "data/cv.pdf",
) -> str:
    """Tailored cold email ke saath user ki CV PDF attach karke Gmail se bhejta hai."""
    _check_creds()
    msg = MIMEMultipart()
    msg["From"] = GMAIL_ADDRESS
    msg["To"] = to_email
    msg["Subject"] = subject
    msg.attach(MIMEText(body, "plain"))

    pdf_file = Path(cv_path)
    if pdf_file.exists():
        with open(pdf_file, "rb") as f:
            part = MIMEApplication(f.read(), _subtype="pdf")
            part.add_header("Content-Disposition", "attachment", filename=pdf_file.name)
            msg.attach(part)

    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
        server.login(GMAIL_ADDRESS, GMAIL_APP_PASSWORD)
        server.send_message(msg)

    return f"Application sent to {to_email} (CV attached: {pdf_file.exists()})"

@mcp.tool()
def fetch_daily_job_notifications(days: int = 1, max_emails: int = 10) -> list[dict]:
    """
    Gmail inbox se pichle N din (default 1 din) ke LinkedIn / Job notifications fetch karta hai.
    """
    _check_creds()
    results = []
    since_date = (datetime.now() - timedelta(days=days)).strftime("%d-%b-%Y")

    with imaplib.IMAP4_SSL("imap.gmail.com") as mail:
        mail.login(GMAIL_ADDRESS, GMAIL_APP_PASSWORD)
        mail.select("inbox")

        # LinkedIn ya Job alerts search karein (pichle 1 din ke)
        status, messages = mail.search(None, f'(SINCE "{since_date}")')
        if status != "OK" or not messages[0]:
            return []

        email_ids = messages[0].split()[::-1]  # Latest pehle

        for eid in email_ids:
            if len(results) >= max_emails:
                break

            _, msg_data = mail.fetch(eid, "(RFC822)")
            msg = email.message_from_bytes(msg_data[0][1])

            sender = msg.get("From", "")
            raw_subject = msg.get("Subject", "")
            decoded_parts = decode_header(raw_subject)
            subject = "".join(
                part.decode(enc or "utf-8", errors="ignore") if isinstance(part, bytes) else part
                for part, enc in decoded_parts
            )

            # Sirf LinkedIn, Job, Hiring, ya Scholarship related notifications filter karein
            filter_keywords = ["linkedin", "job", "hiring", "intern", "scholarship", "career", "indeed", "glassdoor"]
            combined_meta = f"{sender} {subject}".lower()
            if not any(kw in combined_meta for kw in filter_keywords):
                continue

            # Email body extract karein
            body = ""
            if msg.is_multipart():
                for part in msg.walk():
                    ctype = part.get_content_type()
                    if ctype == "text/plain":
                        body = part.get_payload(decode=True).decode(errors="ignore")
                        break
                    elif ctype == "text/html" and not body:
                        body = _clean_html(part.get_payload(decode=True).decode(errors="ignore"))
            else:
                payload = msg.get_payload(decode=True).decode(errors="ignore")
                body = _clean_html(payload) if msg.get_content_type() == "text/html" else payload

            results.append({
                "sender": sender,
                "subject": subject,
                "content": f"Subject: {subject}\n\n{body[:2500]}",
            })

    return results

if __name__ == "__main__":
    mcp.run()
