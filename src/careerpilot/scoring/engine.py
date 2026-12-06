from careerpilot.schemas.candidate import CandidateProfile
from careerpilot.schemas.job import JobRecord
from careerpilot.ai.job_analyzer import normalize_skill
from careerpilot.services.eligibility_service import assess_job_eligibility


SKILL_WEIGHTS = {
    "strong": 1.0,
    "working": 0.75,
    "developing": 0.35,
}


def calculate_technical_match(
    candidate: CandidateProfile,
    job: JobRecord,
) -> dict:
    """
    Calculate preliminary technical-skill coverage.

    Required skills count individually.
    Each alternative group counts as one requirement.
    Preferred skills are reported separately.
    """

    candidate_skills = {}

    for level, skills in candidate.skills.model_dump().items():
        for skill in skills:
            normalized = normalize_skill(skill)

            if normalized not in candidate_skills:
                candidate_skills[normalized] = level

    required_skills = list(job.required_skills or [])

    alternative_groups = list(
        getattr(job, "alternative_skill_groups", []) or []
    )

    preferred_skills = list(job.preferred_skills or [])

    matched_skills = []
    partial_skills = []
    missing_skills = []

    alternative_results = []
    preferred_results = []

    total_score = 0.0
    total_requirements = 0

    # Evaluate mandatory individual skills.
    for skill in required_skills:
        total_requirements += 1

        level = candidate_skills.get(
            normalize_skill(skill)
        )

        if level == "strong":
            total_score += SKILL_WEIGHTS[level]
            matched_skills.append(skill)

        elif level in ("working", "developing"):
            total_score += SKILL_WEIGHTS[level]

            partial_skills.append({
                "skill": skill,
                "level": level,
            })

        else:
            missing_skills.append(skill)

    # Evaluate each OR group as ONE requirement.
    for group in alternative_groups:
        if not group:
            continue

        total_requirements += 1

        options = []

        for skill in group:
            level = candidate_skills.get(
                normalize_skill(skill)
            )

            weight = SKILL_WEIGHTS.get(level, 0.0)

            options.append({
                "skill": skill,
                "level": level or "missing",
                "weight": weight,
            })

        best = max(
            options,
            key=lambda item: item["weight"],
        )

        total_score += best["weight"]

        alternative_results.append({
            "alternatives": group,
            "best_matching_skill": (
                best["skill"]
                if best["weight"] > 0
                else None
            ),
            "level": best["level"],
            "coverage": best["weight"],
            "satisfied": best["weight"] > 0,
        })

    # Evaluate preferred skills separately.
    for skill in preferred_skills:
        level = candidate_skills.get(
            normalize_skill(skill)
        )

        preferred_results.append({
            "skill": skill,
            "level": level or "missing",
            "matched": level is not None,
        })

    if total_requirements == 0:
        technical_score = None
        message = "No required technical skills were extracted."

    else:
        technical_score = round(
            total_score / total_requirements * 100,
            2,
        )
        message = "Preliminary technical-skill coverage."

    return {
        "technical_score": technical_score,
        "matched_skills": matched_skills,
        "partial_skills": partial_skills,
        "missing_skills": missing_skills,
        "alternative_skill_matches": alternative_results,
        "preferred_skill_matches": preferred_results,
        "total_required_requirements": total_requirements,
        "message": message,
    }


def calculate_experience_match(
    candidate: CandidateProfile,
    job: JobRecord,
) -> dict:
    """Compare stated years of experience."""

    required = job.years_required
    actual = candidate.years_of_experience

    if required is None:
        return {
            "experience_status": "unknown",
            "candidate_years": actual,
            "required_years": None,
            "experience_gap": None,
        }

    gap = round(
        max(0, required - actual),
        2,
    )

    status = (
        "meets_stated_years"
        if actual >= required
        else "below_stated_years"
    )

    return {
        "experience_status": status,
        "candidate_years": actual,
        "required_years": required,
        "experience_gap": gap,
    }


def assess_job_fit(
    candidate: CandidateProfile,
    job: JobRecord,
) -> dict:
    """
    Combine technical, experience and eligibility results.

    All assessments remain preliminary.
    """

    technical = calculate_technical_match(
        candidate,
        job,
    )

    experience = calculate_experience_match(
        candidate,
        job,
    )

    eligibility = assess_job_eligibility(
        candidate,
        job,
    )

    return {
        "job_title": job.title,
        "company": job.company,
        "technical_match": technical,
        "experience_match": experience,
        "eligibility": eligibility,
        "assessment_status": "preliminary",
    }