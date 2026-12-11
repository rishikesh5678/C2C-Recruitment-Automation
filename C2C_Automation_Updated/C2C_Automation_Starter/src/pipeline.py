from pathlib import Path

from src.config import OUTPUT_FILE
from src.post_provider import LocalFilePostProvider
from src.filters import find_keyword_matches, is_recent, is_us_based
from src.extractor import extract_emails, likely_recruiter_name
from src.storage import save_records

def run_pipeline(input_path: str | Path) -> dict:
    provider = LocalFilePostProvider(input_path)
    posts = provider.fetch_posts()
    records = []
    keyword_count = 0
    qualified_count = 0

    for post in posts:
        matches = find_keyword_matches(post)
        recent = is_recent(post.get("posted_at", ""))
        us_based = is_us_based(post)
        relevant = bool(matches) and recent and us_based
        emails = extract_emails(post)

        if matches:
            keyword_count += 1
        if relevant:
            qualified_count += 1

        records.append({
            "recruiter_name": likely_recruiter_name(post),
            "recruiter_email": emails[0] if emails else "",
            "all_emails": "; ".join(emails),
            "role": post.get("role") or post.get("title") or "",
            "job_description": post.get("text") or post.get("description") or "",
            "location": post.get("location", ""),
            "posted_at": post.get("posted_at", ""),
            "post_url": post.get("post_url", ""),
            "matched_keywords": "; ".join(matches),
            "is_recent": recent,
            "is_us_based": us_based,
            "is_relevant": relevant,
            "review_status": "REVIEW" if relevant and emails else ("NO_EMAIL_FOUND" if relevant else "NOT_QUALIFIED"),
        })

    output = save_records(records, OUTPUT_FILE)
    return {
        "total": len(posts),
        "keyword_matches": keyword_count,
        "qualified": qualified_count,
        "output": str(output),
    }
