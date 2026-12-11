
import csv
from pathlib import Path
from datetime import datetime, date
from email.message import EmailMessage
from email.utils import parseaddr

BASE_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = BASE_DIR / "output"

HISTORY_FILE = OUTPUT_DIR / "email_sent_history.csv"
RESUME_FILE = BASE_DIR / "resume.pdf"

FOLLOWUP_AFTER_DAYS = 7

# Preview only. Do not enable live sending during testing.
SEND_FOLLOWUPS = False

REQUIRED_FIELDS = [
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
    "replied",
]


def initialize_history():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    if not HISTORY_FILE.exists():
        with open(HISTORY_FILE, "w", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=REQUIRED_FIELDS)
            writer.writeheader()
        return

    with open(HISTORY_FILE, "r", newline="", encoding="utf-8-sig") as file:
        reader = csv.DictReader(file)
        old_fields = reader.fieldnames or []
        records = list(reader)

    missing = [field for field in REQUIRED_FIELDS if field not in old_fields]

    if missing:
        for record in records:
            for field in missing:
                record[field] = "0" if field in (
                    "replied", "followup_count"
                ) else ""

        with open(HISTORY_FILE, "w", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=REQUIRED_FIELDS)
            writer.writeheader()
            writer.writerows(records)

        print("History database updated:", ", ".join(missing))


def load_history():
    with open(HISTORY_FILE, "r", newline="", encoding="utf-8-sig") as file:
        return list(csv.DictReader(file))


def parse_timestamp(value):
    if not value:
        return None

    try:
        return datetime.fromisoformat(
            value.replace("Z", "+00:00")
        ).date()
    except ValueError:
        return None


def get_eligible_followups(records):
    today = date.today()
    eligible = []

    for record in records:
        if record.get("email_sent_status", "").lower() != "sent":
            continue

        if record.get("replied", "0").strip() in ("1", "true", "True"):
            continue

        try:
            followup_count = int(record.get("followup_count") or 0)
        except ValueError:
            continue

        if followup_count != 0:
            continue

        sent_date = parse_timestamp(record.get("timestamp", ""))

        if not sent_date:
            continue

        days_old = (today - sent_date).days

        if days_old == FOLLOWUP_AFTER_DAYS:
            eligible.append(record)

    return eligible


def create_followup(record):
    recruiter_name = record.get("recruiter_name") or "Recruiter"
    role = record.get("role") or "Software Developer"

    email = parseaddr(record.get("recruiter_email", ""))[1]

    original_message_id = record.get("message_id", "").strip()

    if not email or not original_message_id:
        return None

    original_subject = record.get("subject", "").strip()
    subject = original_subject

    if not subject.lower().startswith("re:"):
        subject = "Re: " + subject

    message = EmailMessage()

    message["To"] = email
    message["Subject"] = subject
    message["In-Reply-To"] = original_message_id
    message["References"] = original_message_id

    body = f"""Hello {recruiter_name},

I wanted to follow up on my previous email regarding the {role} opportunity.

I remain interested in the position and would appreciate any update you may be able to share. I have attached my resume again for your consideration.

Thank you for your time.

Regards,
{record.get("candidate") or "Candidate"}
"""

    message.set_content(body)

    if RESUME_FILE.exists():
        with open(RESUME_FILE, "rb") as file:
            message.add_attachment(
                file.read(),
                maintype="application",
                subtype="pdf",
                filename="resume.pdf"
            )

    return message


def main():
    print("\nC2C Follow-Up Automation")
    print("-----------------------")

    initialize_history()

    if not RESUME_FILE.exists():
        print("Resume not found:", RESUME_FILE)
        return

    records = load_history()

    print("Follow-up waiting period:", FOLLOWUP_AFTER_DAYS, "days")
    print("Mode: PREVIEW")

    eligible = get_eligible_followups(records)

    print("Eligible follow-ups:", len(eligible))

    if not eligible:
        print("\nNo eligible follow-ups found.")
        print(
            "This is expected if no successful emails have been "
            "recorded as sent exactly 7 days ago."
        )
        return

    for record in eligible:
        message = create_followup(record)

        if message is None:
            print("Skipped record: missing email or original Message-ID.")
            continue

        print("\n--- FOLLOW-UP PREVIEW ---")
        print("To:", message["To"])
        print("Subject:", message["Subject"])
        print("In-Reply-To:", message["In-Reply-To"])
        print("References:", message["References"])

        body_part = message.get_body(preferencelist=("plain",))

        if body_part:
            print(body_part.get_content())

        print("Attachment:", RESUME_FILE.name)
        print("Preview only. Email was NOT sent.")

    print("\nFollow-up preview completed.")


if __name__ == "__main__":
    main()
