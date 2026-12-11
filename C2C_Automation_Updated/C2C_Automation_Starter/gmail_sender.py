
import csv
import re

from pathlib import Path
from datetime import datetime
from email.message import EmailMessage
from email.utils import make_msgid, parseaddr


BASE_DIR = Path(__file__).resolve().parent

OUTPUT_DIR = BASE_DIR / "output"
CSV_FILE = OUTPUT_DIR / "recruiters.csv"
RESUME_FILE = BASE_DIR / "resume.pdf"
HISTORY_FILE = OUTPUT_DIR / "email_sent_history.csv"

CANDIDATE_NAME = "Rushikesh Suraj Shelhalkar"

# Safety: this module is preview-only.
SEND_EMAILS = False

HISTORY_FIELDS = [
    "recruiter_name",
    "recruiter_email",
    "role",
    "post_url",
    "candidate",
    "email_sent_status",
    "timestamp",
    "subject",
    "message_id",
    "followup_count",
    "last_followup_at",
]


def load_recruiters():
    if not CSV_FILE.exists():
        raise FileNotFoundError(f"Recruiter CSV not found: {CSV_FILE}")

    with CSV_FILE.open("r", newline="", encoding="utf-8-sig") as file:
        return list(csv.DictReader(file))


def initialize_history():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    if not HISTORY_FILE.exists():
        with HISTORY_FILE.open("w", newline="", encoding="utf-8-sig") as file:
            writer = csv.DictWriter(file, fieldnames=HISTORY_FIELDS)
            writer.writeheader()


def load_sent_emails():
    sent = set()

    if not HISTORY_FILE.exists():
        return sent

    with HISTORY_FILE.open("r", newline="", encoding="utf-8-sig") as file:
        for row in csv.DictReader(file):
            status = (
                row.get("email_sent_status", "")
                or row.get("status", "")
            ).strip().lower()

            if status == "sent":
                email = row.get("recruiter_email", "").strip().lower()
                if email:
                    sent.add(email)

    return sent


def is_qualified(recruiter):
    recent = recruiter.get("is_recent", "").strip().lower() == "true"
    us_based = recruiter.get("is_us_based", "").strip().lower() == "true"
    relevant = recruiter.get("is_relevant", "").strip().lower() == "true"

    return recent and us_based and relevant


def valid_email(email):
    email = parseaddr(email or "")[1].strip().lower()

    if not email:
        return False

    if email.endswith(("@example.com", "@example.org", "@example.net")):
        return False

    pattern = r"^[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}$"
    return bool(re.match(pattern, email, re.IGNORECASE))


def extract_keywords(value):
    if not value:
        return []

    if isinstance(value, list):
        items = value
    else:
        items = re.split(r"[,;|]", value)

    return [item.strip() for item in items if item.strip()][:3]


def create_email(recruiter):
    name = recruiter.get("recruiter_name", "").strip() or "Recruiter"
    role = recruiter.get("role", "").strip() or "Software Developer"
    description = recruiter.get("job_description", "").strip()
    post_url = recruiter.get("post_url", "").strip()
    email = recruiter.get("recruiter_email", "").strip()

    keywords = extract_keywords(recruiter.get("matched_keywords", ""))

    message = EmailMessage()
    message["To"] = email
    message["Subject"] = f"Interest in {role} opportunity"
    message_id = make_msgid()
    message["Message-ID"] = message_id

    body = f"""Hello {name},

I came across your recruitment post and wanted to express my interest in the {role} opportunity.

I am interested in learning and contributing to software development projects. The requirements mentioned in your post caught my attention.

"""

    if keywords:
        body += "Relevant keywords from your post: "
        body += ", ".join(keywords) + "\n\n"

    if description:
        body += "Your post mentions:\n"
        body += description[:400].strip() + "\n\n"

    if post_url:
        body += f"Original post: {post_url}\n\n"

    body += f"""I would be happy to share my profile and discuss whether my background aligns with the role.

Regards,
{CANDIDATE_NAME}
"""

    message.set_content(body)

    if RESUME_FILE.exists():
        with RESUME_FILE.open("rb") as file:
            message.add_attachment(
                file.read(),
                maintype="application",
                subtype="pdf",
                filename="Resume.pdf"
            )

    return message, message_id


def main():
    print("\nC2C Gmail Outreach")
    print("------------------")

    initialize_history()

    if not RESUME_FILE.exists():
        print(f"Resume not found: {RESUME_FILE}")
        return

    recruiters = load_recruiters()
    sent_emails = load_sent_emails()

    qualified = [r for r in recruiters if is_qualified(r)]

    print("Mode: PREVIEW ONLY")
    print("Total recruiter records:", len(recruiters))
    print("Qualified recruiter records:", len(qualified))

    processed = 0

    for recruiter in qualified:
        email = recruiter.get("recruiter_email", "").strip().lower()

        if not valid_email(email):
            print("Skipped invalid or placeholder email:", email or "(empty)")
            continue

        if email in sent_emails:
            print("Skipped previously contacted recruiter:", email)
            continue

        message, message_id = create_email(recruiter)

        print("\n--- EMAIL PREVIEW (NOT SENT) ---")
        print("To:", email)
        print("Subject:", message["Subject"])
        print(message.get_body(preferencelist=("plain",)).get_content())

        print("Attachment:", RESUME_FILE.name)
        print("Preview only. Email was NOT sent.")

        processed += 1

    print("\nOutreach process completed.")
    print("Qualified records:", len(qualified))
    print("Email previews generated:", processed)
    print("History file:", HISTORY_FILE)
    print("No emails were sent or marked as sent.")


if __name__ == "__main__":
    main()
