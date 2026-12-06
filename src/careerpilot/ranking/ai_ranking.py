def calculate_ai_priority(job: dict) -> dict:
    result = job.copy()

    base_score = job.get("international_priority_score", 0)

    analysis = job.get("ai_analysis", {})

    if analysis.get("analysis_status") != "preliminary":
        result["ai_priority_score"] = base_score
        result["ai_ranking_status"] = "not_analyzed"
        return result

    matched = analysis.get("matched_skills_by_level", {})

    strong = len(matched.get("strong", []))
    working = len(matched.get("working", []))
    developing = len(matched.get("developing", []))

    missing_skills = analysis.get(
        "missing_required_skills", []
    )

    unverified_skills = set(
        analysis.get("unverified_required_skills", [])
    )

    missing = len([
        skill
        for skill in missing_skills
        if skill not in unverified_skills
    ])

    unverified = len(
        analysis.get("unverified_required_skills", [])
    )

    experience_gap = analysis.get("experience_gap_years")

    skill_adjustment = (
        strong * 3
        + working * 2
        + developing * 1
        - missing * 4
    )

    experience_adjustment = 0

    if experience_gap is not None and experience_gap > 0:
        experience_adjustment = -min(
            experience_gap * 5,
            20,
        )

    result["ai_priority_score"] = (
        base_score
        + skill_adjustment
        + experience_adjustment
    )

    review_items = analysis.get(
        "technical_requirements_for_review", []
    )

    result["ai_ranking_status"] = (
        "needs_review"
        if unverified or review_items
        else "preliminary"
    )

    result["ai_ranking_explanation"] = {
        "base_score": base_score,
        "skill_adjustment": skill_adjustment,
        "experience_adjustment": experience_adjustment,
        "unverified_required_count": unverified,
    }

    return result


def rank_ai_jobs(jobs: list[dict]) -> list[dict]:
    ranked = [
        calculate_ai_priority(job)
        for job in jobs
    ]

    ranked.sort(
        key=lambda job: job["ai_priority_score"],
        reverse=True,
    )

    return ranked
