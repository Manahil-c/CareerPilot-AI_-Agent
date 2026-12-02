from careerpilot.eligibility.remote import classify_remote_eligibility


def enrich_jobs_with_eligibility(
    jobs: list[dict],
    candidate_country: str = "Pakistan",
) -> list[dict]:

    results = []

    for job in jobs:
        enriched = job.copy()

        eligibility = classify_remote_eligibility(
            job,
            candidate_country,
        )

        enriched["remote_eligibility"] = eligibility["eligibility"]
        enriched["eligibility_reason"] = eligibility["reason"]

        results.append(enriched)

    return results
