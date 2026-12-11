"""Gmail outreach helper.

Safe by default: generates an email preview and never sends unless the caller
explicitly confirms with the exact word SEND. Credentials are read from the
local environment; never hard-code or print them.
"""

from __future__ import annotations

import csv
import os
import smtplib
import ssl
from datetime import datetime, timezone
from email.message import EmailMessage
from email.utils import make_msgid
from pathlib import Path
from typing import Iterable

HISTORY_FILE = Path("output/email_sent_history.csv")
HISTORY_FIELDS = ["recruiter_email", "role", "post_url", "subject", "message_id", "status", "timestamp"]
JD_KEYWORDS = [
    "Java", "Spring Boot", "Python", "Django", "Flask", "JavaScript",
    "TypeScript", "React", "Node.js", "Express", "PostgreSQL", "MySQL", "SQL", "MongoDB", "AWS", "Azure", "Docker", "Kubernetes",
    "REST API", "Microservices", "Git", "Jenkins", "HTML", "CSS",
]


def _history_rows(path: str | Path = HISTORY_FILE) -> list[dict[str, str]]:
    history_path = Path(path)
    if not history_path.exists():
        return []
    with history_path.open("r", newline="", encoding="utf-8-sig") as handle:
        return list(csv.DictReader(handle))


def was_already_contacted(email: str, path: str | Path = HISTORY_FILE) -> bool:
    normalized = email.strip().lower()
    if not normalized:
        return False
    return any(
        row.get("recruiter_email", "").strip().lower() == normalized
        and row.get("status", "").strip().lower() == "sent"
        for row in _history_rows(path)
    )


def extract_technology_hooks(job_description: str, limit: int = 3) -> list[str]:
    text = (job_description or "").lower()
    found = []
    for keyword in JD_KEYWORDS:
        if keyword.lower() in text and keyword not in found:
            found.append(keyword)
        if len(found) >= limit:
            break
    return found


def build_email(
    recruiter_name: str,
    recruiter_email: str,
    role: str,
    job_description: str,
    candidate_name: str,
    candidate_email: str = "",
) -> EmailMessage:
    """Build a personalized plain-text email; does not send it."""
    if not recruiter_email or "@" not in recruiter_email:
        raise ValueError("A valid recruiter email address is required.")
    if not candidate_name.strip():
        raise ValueError("Set CANDIDATE_NAME in your local environment first.")

    hooks = extract_technology_hooks(job_description)
    hook_sentence = (
        "I noticed the role mentions " + ", ".join(hooks) + "."
        if hooks else
        "I came across your opening and wanted to ask whether you are still considering candidates."
    )
    greeting_name = recruiter_name.strip() if recruiter_name and recruiter_name != "Unknown" else "there"
    subject = f"Interest in {role or 'your open position'} opportunity"
    body = (
        f"Hi {greeting_name},\n\n"
        f"{hook_sentence} I’m reaching out to express interest in the {role or 'position'} opportunity.\n\n"
        "I would be happy to share my profile and discuss whether my background aligns with the role. "
        "Please let me know if the position is still open and whether you are accepting profiles.\n\n"
        f"Regards,\n{candidate_name.strip()}"
    )

    message = EmailMessage()
    message["To"] = recruiter_email.strip()
    message["From"] = candidate_email.strip() or ""
    message["Subject"] = subject
    message["Message-ID"] = make_msgid()
    message.set_content(body)
    return message


def save_history(
    recruiter_email: str,
    role: str,
    post_url: str,
    subject: str,
    message_id: str,
    status: str,
    path: str | Path = HISTORY_FILE,
) -> None:
    history_path = Path(path)
    history_path.parent.mkdir(parents=True, exist_ok=True)
    exists = history_path.exists()
    with history_path.open("a", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=HISTORY_FIELDS)
        if not exists or history_path.stat().st_size == 0:
            writer.writeheader()
        writer.writerow({
            "recruiter_email": recruiter_email.strip().lower(),
            "role": role,
            "post_url": post_url,
            "subject": subject,
            "message_id": message_id,
            "status": status,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        })


def send_one_email(message: EmailMessage, confirmation: str) -> str:
    """Send one email only after exact confirmation and local Gmail setup."""
    if confirmation != "SEND":
        raise PermissionError("Sending cancelled. Type the exact word SEND to authorize one email.")
    if os.getenv("EMAIL_PREVIEW_ONLY", "true").strip().lower() != "false":
        raise PermissionError("Preview-only mode is enabled. Set EMAIL_PREVIEW_ONLY=false locally to enable sending.")

    gmail_email = os.getenv("GMAIL_EMAIL", "").strip()
    app_password = os.getenv("GMAIL_APP_PASSWORD", "").replace(" ", "")
    if not gmail_email or not app_password:
        raise RuntimeError("Set GMAIL_EMAIL and GMAIL_APP_PASSWORD in your local .env file.")
    message.replace_header("From", gmail_email) if message.get("From") else message.__setitem__("From", gmail_email)

    context = ssl.create_default_context()
    try:
        with smtplib.SMTP("smtp.gmail.com", 587, timeout=20) as server:
            server.ehlo()
            server.starttls(context=context)
            server.ehlo()
            server.login(gmail_email, app_password)
            server.send_message(message)
    except (smtplib.SMTPException, OSError):
        with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=20, context=context) as server:
            server.login(gmail_email, app_password)
            server.send_message(message)
    return message["Message-ID"]


def preview_text(message: EmailMessage) -> str:
    return (
        f"To: {message['To']}\n"
        f"Subject: {message['Subject']}\n\n"
        f"{message.get_content()}"
    )
