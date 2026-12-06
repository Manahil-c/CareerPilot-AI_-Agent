import re
from html import unescape

from careerpilot.services.profile_service import load_candidate_profile


SENIORITY_ADJUSTMENTS = {
    "internship": -15,
    "graduate": -10,
    "entry": -5,
    "mid": 15,
    "unspecified": 5,
    "senior": 5,
    "staff": -10,
    "architect": -10,
}


def normalize_text(text):
    text = unescape(text or "")
    text = re.sub(r"<[^>]+>", " ", text)
    return text.casefold()


def skill_mentioned(skill, description):
    pattern = r"(?<!\w)" + re.escape(skill.casefold()) + r"(?!\w)"
    return bool(re.search(pattern, description))


def apply_career_fit(ranked_jobs: list[dict]) -> list[dict]:
    candidate = load_candidate_profile()
    results = []

    for job in ranked_jobs:
        enriched = job.copy()

        seniority = job.get("seniority", "unspecified")

        adjustment = SENIORITY_ADJUSTMENTS.get(
            seniority, 0
        )

        description = normalize_text(
            job.get("description", "")
        )

        matched = {
            "strong": [],
            "working": [],
            "developing": [],
        }

        not_mentioned = []

        for level in matched:
            for skill in getattr(candidate.skills, level):
                if skill_mentioned(skill, description):
                    matched[level].append(skill)
                else:
                    not_mentioned.append(skill)

        enriched["career_fit_score"] = (
            job["preliminary_score"] + adjustment
        )

        enriched["matched_skills_by_level"] = matched
        enriched["profile_skills_not_mentioned"] = not_mentioned

        enriched["career_fit_explanation"] = (
            f"Preliminary score: {job['preliminary_score']}. "
            f"Seniority adjustment: {adjustment}. "
            f"Matched strong skills: {len(matched['strong'])}. "
            f"Matched working skills: {len(matched['working'])}. "
            f"Matched developing skills: {len(matched['developing'])}."
        )

        results.append(enriched)

    results.sort(
        key=lambda job: job["career_fit_score"],
        reverse=True,
    )

    return results
