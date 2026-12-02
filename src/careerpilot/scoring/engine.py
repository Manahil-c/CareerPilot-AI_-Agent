from careerpilot.schemas.candidate import CandidateProfile
from careerpilot.schemas.job import JobRecord


SKILL_WEIGHTS = {
    "strong": 1.0,
    "working": 0.75,
    "developing": 0.35,
}


def calculate_technical_match(
    candidate: CandidateProfile,
    job: JobRecord,
) -> dict:

    required_skills = job.required_skills

    if not required_skills:
        return {
            "technical_score": None,
            "matched_skills": [],
            "partial_skills": [],
            "missing_skills": [],
            "message": "No required skills were extracted."
        }

    candidate_skills = {
        skill.strip().casefold(): level
        for level, skills in candidate.skills.model_dump().items()
        for skill in skills
    }

    total_score = 0.0
    matched_skills = []
    partial_skills = []
    missing_skills = []

    for skill in required_skills:
        level = candidate_skills.get(skill.strip().casefold())

        if level == "strong":
            total_score += SKILL_WEIGHTS["strong"]
            matched_skills.append(skill)

        elif level in ["working", "developing"]:
            total_score += SKILL_WEIGHTS[level]
            partial_skills.append({
                "skill": skill,
                "level": level,
            })

        else:
            missing_skills.append(skill)

    technical_score = round(
        (total_score / len(required_skills)) * 100,
        2
    )

    return {
        "technical_score": technical_score,
        "matched_skills": matched_skills,
        "partial_skills": partial_skills,
        "missing_skills": missing_skills,
    }
