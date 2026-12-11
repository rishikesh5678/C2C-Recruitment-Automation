"""Select a qualified recruiter record and preview its personalized email."""
import csv
import os
from pathlib import Path

from src.gmail_sender import build_email, preview_text, was_already_contacted

RECRUITERS_FILE = Path("output/recruiters.csv")


def main():
    if not RECRUITERS_FILE.exists():
        print("Recruiter CSV not found. Run python main.py first.")
        return

    with RECRUITERS_FILE.open("r", newline="", encoding="utf-8-sig") as handle:
        records = list(csv.DictReader(handle))

    eligible = [
        row for row in records
        if row.get("is_relevant", "").lower() == "true"
        and row.get("recruiter_email", "").strip()
    ]
    if not eligible:
        print("No qualified records with email addresses found.")
        return

    print("\nQualified recruiter records")
    print("---------------------------")
    for index, row in enumerate(eligible, start=1):
        print(f"{index}. {row['recruiter_name']} | {row['recruiter_email']} | {row['role']}")

    try:
        choice = int(input("Choose a recruiter to preview (number): ").strip())
        if choice < 1 or choice > len(eligible):
            raise ValueError
    except ValueError:
        print("Invalid selection.")
        return

    record = eligible[choice - 1]
    if was_already_contacted(record["recruiter_email"]):
        print("This email address is already marked as contacted. Draft not generated.")
        return

    candidate_name = os.getenv("CANDIDATE_NAME", "").strip() or input("Your candidate name: ").strip()
    candidate_email = os.getenv("CANDIDATE_EMAIL", "").strip()
    message = build_email(
        recruiter_name=record.get("recruiter_name", "Unknown"),
        recruiter_email=record["recruiter_email"],
        role=record.get("role", ""),
        job_description=record.get("job_description", ""),
        candidate_name=candidate_name,
        candidate_email=candidate_email,
    )

    print("\n--- EMAIL PREVIEW (NOT SENT) ---")
    print(preview_text(message))
    print("\nNo email has been sent. This command only creates a preview.")


if __name__ == "__main__":
    main()
