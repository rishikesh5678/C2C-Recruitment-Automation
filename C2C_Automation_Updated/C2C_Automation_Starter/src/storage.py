import csv
from pathlib import Path

FIELDNAMES = [
    "recruiter_name", "recruiter_email", "all_emails", "role", "job_description", "location",
    "posted_at", "post_url", "matched_keywords", "is_recent", "is_us_based",
    "is_relevant", "review_status"
]

def save_records(records: list[dict], output_path: str | Path) -> Path:
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=FIELDNAMES)
        writer.writeheader()
        writer.writerows(records)
    return path
