import re
from html import unescape


def clean_text(text: str) -> str:
    text = unescape(text or "")
    text = re.sub(r"<[^>]+>", " ", text)
    return re.sub(r"\s+", " ", text).casefold().strip()


def classify_sponsorship(job: dict) -> dict:
    description = clean_text(job.get("description") or "")

    negative_patterns = [
        r"\bno visa sponsorship\b",
        r"\bvisa sponsorship is not available\b",
        r"\bwe do not sponsor\b",
        r"\bwill not sponsor\b",
        r"\bunable to sponsor\b",
        r"\bwithout sponsorship\b",
    ]

    positive_patterns = [
        r"\bvisa sponsorship available\b",
        r"\bvisa sponsorship is available\b",
        r"\bwe provide visa sponsorship\b",
        r"\bwe offer visa sponsorship\b",
        r"\bwill sponsor work visas\b",
    ]

    relocation_patterns = [
        r"\brelocation assistance\b",
        r"\brelocation support\b",
        r"\brelocation package\b",
    ]

    authorization_patterns = [
        r"\bmust be authorized to work\b",
        r"\bexisting work authorization\b",
        r"\blegally authorized to work\b",
    ]

    def has_match(patterns):
        return any(re.search(pattern, description) for pattern in patterns)

    if has_match(negative_patterns):
        status = "not_available"
        reason = "Job description explicitly indicates sponsorship is unavailable."

    elif has_match(positive_patterns):
        status = "mentioned_available"
        reason = "Job description explicitly mentions visa sponsorship."

    else:
        status = "unknown"
        reason = "No clear sponsorship statement found."

    return {
        "sponsorship_status": status,
        "sponsorship_reason": reason,
        "relocation_mentioned": has_match(relocation_patterns),
        "work_authorization_required": has_match(authorization_patterns),
    }
