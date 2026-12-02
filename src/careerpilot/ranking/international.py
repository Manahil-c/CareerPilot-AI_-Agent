def international_priority(job: dict) -> dict:
    score = job.get("career_fit_score", 0)

    remote = job.get("remote_eligibility", "unknown")
    sponsorship = job.get("sponsorship", "unknown")
    relocation = job.get("relocation_mentioned", False)

    if remote == "potentially_eligible":
        score += 25

    elif remote == "needs_verification":
        score += 5

    elif remote == "restricted":
        score -= 50

    if sponsorship == "mentioned_available":
        score += 20

    elif sponsorship == "not_available":
        score -= 15

    if relocation:
        score += 10

    result = job.copy()
    result["international_priority_score"] = score

    return result


def rank_international_jobs(jobs: list[dict]) -> list[dict]:
    ranked = [
        international_priority(job)
        for job in jobs
    ]

    ranked.sort(
        key=lambda job: job["international_priority_score"],
        reverse=True,
    )

    return ranked
