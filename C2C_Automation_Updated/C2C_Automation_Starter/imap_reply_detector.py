
import csv
import imaplib
import os
import email
from email.header import decode_header
from email.utils import parseaddr
from datetime import datetime, timedelta, timezone
from pathlib import Path

from dotenv import load_dotenv


BASE_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = BASE_DIR / "output"
HISTORY_FILE = OUTPUT_DIR / "email_sent_history.csv"

load_dotenv(BASE_DIR / ".env")

GMAIL_EMAIL = os.getenv("GMAIL_EMAIL", "")
GMAIL_APP_PASSWORD = os.getenv("GMAIL_APP_PASSWORD", "")

IMAP_SERVER = "imap.gmail.com"
IMAP_PORT = 993
BATCH_SIZE = 100
DEFAULT_DAYS = 30


def decode_value(value):
    if not value:
        return ""

    decoded_parts = decode_header(value)
    result = []

    for part, encoding in decoded_parts:
        if isinstance(part, bytes):
            result.append(
                part.decode(encoding or "utf-8", errors="replace")
            )
        else:
            result.append(part)

    return "".join(result)


def load_history():
    if not HISTORY_FILE.exists():
        raise FileNotFoundError(
            f"History file not found: {HISTORY_FILE}"
        )

    with open(
        HISTORY_FILE, "r", newline="", encoding="utf-8-sig"
    ) as file:
        reader = csv.DictReader(file)
        fields = reader.fieldnames or []
        records = list(reader)

    if "replied" not in fields:
        fields.append("replied")
        for record in records:
            record["replied"] = "0"

    return fields, records


def save_history(fields, records):
    with open(
        HISTORY_FILE, "w", newline="", encoding="utf-8"
    ) as file:
        writer = csv.DictWriter(
            file,
            fieldnames=fields,
            extrasaction="ignore"
        )
        writer.writeheader()
        writer.writerows(records)


def get_search_date(records):
    dates = []

    for record in records:
        if record.get("email_sent_status", "").lower() != "sent":
            continue

        if record.get("replied", "0").strip() in ("1", "true", "True"):
            continue

        timestamp = record.get("timestamp", "")

        try:
            sent_at = datetime.fromisoformat(
                timestamp.replace("Z", "+00:00")
            )
            dates.append(sent_at.date())

        except (ValueError, TypeError):
            continue

    if dates:
        oldest_date = min(dates)
    else:
        oldest_date = (
            datetime.now(timezone.utc).date()
            - timedelta(days=DEFAULT_DAYS)
        )

    return oldest_date.strftime("%d-%b-%Y")


def get_pending_emails(records):
    pending = set()

    for record in records:
        if record.get("email_sent_status", "").lower() != "sent":
            continue

        if record.get("replied", "0").strip() in ("1", "true", "True"):
            continue

        address = parseaddr(
            record.get("recruiter_email", "")
        )[1].lower().strip()

        if address:
            pending.add(address)

    return pending


def check_inbox():
    print("\nConnecting to Gmail IMAP...")

    mail = imaplib.IMAP4_SSL(IMAP_SERVER, IMAP_PORT)

    try:
        mail.login(GMAIL_EMAIL, GMAIL_APP_PASSWORD)

        # Read-only mode: inbox messages are not modified.
        status, _ = mail.select("INBOX", readonly=True)

        if status != "OK":
            raise RuntimeError("Could not open Gmail INBOX.")

        print("Gmail connection successful.")
        return mail

    except Exception:
        mail.logout()
        raise


def scan_messages(mail, search_date, pending_emails):
    print("\nSearching inbox from:", search_date)

    status, data = mail.search(
        None,
        "SINCE",
        search_date
    )

    if status != "OK":
        raise RuntimeError("Gmail inbox search failed.")

    message_ids = data[0].split()
    print("Inbox messages found:", len(message_ids))

    replied_emails = set()

    for start in range(0, len(message_ids), BATCH_SIZE):
        batch = message_ids[start:start + BATCH_SIZE]

        for message_id in batch:
            status, response = mail.fetch(
                message_id,
                "(BODY.PEEK[HEADER.FIELDS (FROM SUBJECT DATE)])"
            )

            if status != "OK":
                continue

            for item in response:
                if not isinstance(item, tuple):
                    continue

                message = email.message_from_bytes(item[1])

                sender = decode_value(
                    message.get("From", "")
                )

                sender_email = parseaddr(sender)[1].lower().strip()

                if sender_email in pending_emails:
                    replied_emails.add(sender_email)
                    print("Recruiter reply detected:", sender_email)

    return replied_emails


def main():
    print("\nC2C Gmail Reply Detector")
    print("------------------------")

    if not GMAIL_EMAIL or not GMAIL_APP_PASSWORD:
        print("Gmail credentials are missing from .env.")
        print("Required: GMAIL_EMAIL and GMAIL_APP_PASSWORD")
        return

    fields, records = load_history()

    pending_emails = get_pending_emails(records)

    if not pending_emails:
        print("No unreplied successful outreach records found.")
        return

    search_date = get_search_date(records)

    mail = None

    try:
        mail = check_inbox()

        replied_emails = scan_messages(
            mail,
            search_date,
            pending_emails
        )

        updated = 0

        for record in records:
            address = parseaddr(
                record.get("recruiter_email", "")
            )[1].lower().strip()

            if address in replied_emails:
                record["replied"] = "1"
                updated += 1

        save_history(fields, records)

        print("\nReply scan completed.")
        print("New recruiter replies:", updated)
        print("History updated:", HISTORY_FILE)

    except Exception as error:
        print("\nIMAP error:", error)

    finally:
        if mail:
            try:
                mail.logout()
            except Exception:
                pass


if __name__ == "__main__":
    main()
