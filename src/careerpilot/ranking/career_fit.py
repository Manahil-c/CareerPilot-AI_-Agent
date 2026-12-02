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


def apply_career_fit(ranked_jobs: list[dict]) -> list[dict]:
    results = []

    for job in ranked_jobs:
        enriched = job.copy()

        seniority = job.get("seniority", "unspecified")

        adjustment = SENIORITY_ADJUSTMENTS.get(
            seniority,
            0,
        )

        enriched["career_fit_score"] = (
            job["preliminary_score"] + adjustment
        )

        results.append(enriched)

    results.sort(
        key=lambda job: job["career_fit_score"],
        reverse=True,
    )

    return results
