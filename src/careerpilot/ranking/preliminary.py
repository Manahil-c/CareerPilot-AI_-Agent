import re
from html import unescape

from careerpilot.services.profile_service import load_candidate_profile


ROLE_TERMS = {
    "devops": 25,
    "site reliability": 25,
    "sre": 25,
    "cloud infrastructure": 25,
    "platform engineer": 25,
    "infrastructure engineer": 25,
    "cloud engineer": 25,
    "automation engineer": 20,
    "production engineer": 20,
    "ai devops": 20,
    "ai platform": 20,
    "ai automation": 20,
    "llmops": 15,
    "mlops": 15,
}


EXCLUDED_TERMS = [
    "executive assistant",
    "product manager",
    "finance",
    "sales",
    "marketing",
    "recruiter",
    "legal",
    "engineering manager",
    "research scientist",
    "frontend",
]


def clean_text(text: str) -> str:
    text = unescape(text or "")
    return re.sub(r"<[^>]+>", " ", text).casefold()


def preliminary_score(job: dict, candidate) -> dict:
    title = (job.get("title") or "").casefold()
    description = clean_text(job.get("description", ""))

    if any(term in title for term in EXCLUDED_TERMS):
        return {
            "score": 0,
            "reason": "Excluded role category",
        }

    score = 0

    for term, points in ROLE_TERMS.items():
        if term in title:
            score = max(score, points)

    skills = candidate.skills.model_dump()

    weights = {
        "strong": 3,
        "working": 2,
        "developing": 1,
    }

    matched = []

    for level, skill_list in skills.items():
        for skill in skill_list:
            skill_name = skill.casefold()

            if skill_name in description:
                score += weights[level]
                matched.append(skill)

    return {
        "score": score,
        "matched_skills": matched,
    }


def rank_jobs(jobs: list[dict]) -> list[dict]:
    candidate = load_candidate_profile()
    ranked = []

    for job in jobs:
        result = preliminary_score(job, candidate)

        if result["score"] <= 0:
            continue

        enriched = job.copy()

        enriched["preliminary_score"] = result["score"]
        enriched["preliminary_matched_skills"] = result.get(
            "matched_skills", []
        )

        ranked.append(enriched)

    ranked.sort(
        key=lambda job: job["preliminary_score"],
        reverse=True,
    )

    return ranked
