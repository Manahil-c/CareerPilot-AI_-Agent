import re


SENIORITY_PATTERNS = {
    "internship": [
        r"\bintern\b",
        r"\binternship\b",
        r"\bco-op\b",
        r"\bworking student\b",
    ],

    "graduate": [
        r"\bgraduate\b",
        r"\bnew grad\b",
        r"\bfresher\b",
        r"\btrainee\b",
    ],

    "entry": [
        r"\bjunior\b",
        r"\bassociate\b",
        r"\bentry.level\b",
        r"\bengineer i\b",
    ],

    "mid": [
        r"\bmid.level\b",
        r"\bintermediate\b",
        r"\bengineer ii\b",
    ],

    "senior": [
        r"\bsenior\b",
        r"\bsr\.?\b",
        r"\bengineer iii\b",
    ],

    "staff": [
        r"\bstaff\b",
        r"\blead\b",
        r"\bprincipal\b",
    ],

    "architect": [
        r"\barchitect\b",
        r"\bdistinguished\b",
    ],
}


def classify_seniority(title: str) -> str:
    title = title.casefold()

    for level, patterns in SENIORITY_PATTERNS.items():
        if any(re.search(pattern, title) for pattern in patterns):
            return level

    return "unspecified"


def add_seniority(jobs: list[dict]) -> list[dict]:
    results = []

    for job in jobs:
        enriched = job.copy()

        enriched["seniority"] = classify_seniority(
            job.get("title") or ""
        )

        results.append(enriched)

    return results
