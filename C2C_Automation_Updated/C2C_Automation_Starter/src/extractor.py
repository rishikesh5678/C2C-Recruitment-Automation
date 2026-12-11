import re

EMAIL_PATTERN = re.compile(r"[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}", re.IGNORECASE)

def extract_emails(post: dict) -> list[str]:
    text = " ".join(str(post.get(k, "")) for k in ("text", "description", "author_email"))
    return sorted(set(EMAIL_PATTERN.findall(text)), key=str.lower)

def likely_recruiter_name(post: dict) -> str:
    return str(post.get("author") or post.get("recruiter_name") or "Unknown").strip()
