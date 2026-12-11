
import re
from datetime import datetime, timedelta, timezone

from src.config import SEARCH_KEYWORDS, LOOKBACK_HOURS


RECRUITMENT_TERMS = [
    "c2c",
    "corp to corp",
    "w2",
    "bench",
    "hotlist",
]

# Supports Java Backend Developer, Java Full Stack Developer,
# Java Developer, Python Developer, React Developer, etc.
DEVELOPER_ROLE_PATTERNS = [
    r"\bjava(?:\s+(?:backend|back[\s-]?end|frontend|front[\s-]?end|full[\s-]?stack))?\s+(?:developer|engineer)\b",
    r"\bpython\s+(?:developer|engineer)\b",
    r"\breact\s+(?:developer|engineer)\b",
    r"\bfull[\s-]?stack\s+(?:developer|engineer)\b",
    r"\bsoftware\s+(?:developer|engineer)\b",
    r"\bfrontend\s+(?:developer|engineer)\b",
    r"\bfront[\s-]?end\s+(?:developer|engineer)\b",
    r"\bbackend\s+(?:developer|engineer)\b",
    r"\bback[\s-]?end\s+(?:developer|engineer)\b",
]

US_STATES = {
    "AL", "AK", "AZ", "AR", "CA", "CO", "CT", "DE", "FL",
    "GA", "HI", "ID", "IL", "IN", "IA", "KS", "KY", "LA",
    "ME", "MD", "MA", "MI", "MN", "MS", "MO", "MT", "NE",
    "NV", "NH", "NJ", "NM", "NY", "NC", "ND", "OH", "OK",
    "OR", "PA", "RI", "SC", "SD", "TN", "TX", "UT", "VT",
    "VA", "WA", "WV", "WI", "WY", "DC",
}

US_INDICATORS = [
    "united states",
    "usa",
    "u.s.a.",
    "remote - us",
    "remote, usa",
    "based in usa",
]


def _get_post_text(post: dict) -> str:
    fields = [
        post.get("text", ""),
        post.get("title", ""),
        post.get("role", ""),
        post.get("description", ""),
    ]

    return " ".join(
        str(value) for value in fields if value
    ).lower()


def find_keyword_matches(post: dict, keywords=None) -> list[str]:
    text = _get_post_text(post)

    has_developer_role = any(
        re.search(pattern, text, re.IGNORECASE)
        for pattern in DEVELOPER_ROLE_PATTERNS
    )

    matched_recruitment_terms = [
        term for term in RECRUITMENT_TERMS
        if re.search(
            r"(?<![a-z0-9])"
            + re.escape(term)
            + r"(?![a-z0-9])",
            text,
            re.IGNORECASE,
        )
    ]

    if not has_developer_role or not matched_recruitment_terms:
        return []

    search_terms = (
        keywords if keywords is not None else SEARCH_KEYWORDS
    )

    matched = []

    for keyword in search_terms:
        keyword = str(keyword).strip()

        if not keyword:
            continue

        pattern = (
            r"(?<![a-z0-9])"
            + re.escape(keyword.lower())
            + r"(?![a-z0-9])"
        )

        if re.search(pattern, text):
            matched.append(keyword)

    return matched


def is_recent(posted_at: str, now=None) -> bool:
    if not posted_at:
        return False

    try:
        post_time = datetime.fromisoformat(
            str(posted_at).replace("Z", "+00:00")
        )

        if post_time.tzinfo is None:
            post_time = post_time.replace(tzinfo=timezone.utc)

        if now is None:
            now = datetime.now(timezone.utc)
        elif now.tzinfo is None:
            now = now.replace(tzinfo=timezone.utc)

        age = now - post_time

        return timedelta(0) <= age <= timedelta(
            hours=LOOKBACK_HOURS
        )

    except (ValueError, TypeError, OverflowError):
        return False


def is_us_based(post: dict) -> bool:
    location = str(
        post.get("location", "")
    ).strip().lower()

    if not location:
        return False

    if any(
        indicator in location
        for indicator in US_INDICATORS
    ):
        return True

    location_parts = {
        part.strip().upper()
        for part in re.split(r"[,|]", location)
    }

    if location_parts.intersection(US_STATES):
        return True

    state_names = [
        "alabama", "alaska", "arizona", "arkansas",
        "california", "colorado", "connecticut", "delaware",
        "florida", "georgia", "hawaii", "idaho", "illinois",
        "indiana", "iowa", "kansas", "kentucky", "louisiana",
        "maine", "maryland", "massachusetts", "michigan",
        "minnesota", "mississippi", "missouri", "montana",
        "nebraska", "nevada", "new hampshire", "new jersey",
        "new mexico", "new york", "north carolina",
        "north dakota", "ohio", "oklahoma", "oregon",
        "pennsylvania", "rhode island", "south carolina",
        "south dakota", "tennessee", "texas", "utah",
        "vermont", "virginia", "washington",
        "west virginia", "wisconsin", "wyoming",
    ]

    return any(
        re.search(
            r"\b" + re.escape(state) + r"\b",
            location
        )
        for state in state_names
    )