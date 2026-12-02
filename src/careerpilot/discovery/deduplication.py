def deduplicate_jobs(jobs: list[dict]) -> list[dict]:
    seen = set()
    unique_jobs = []

    for job in jobs:
        company = (job.get("company") or "").casefold()
        job_id = str(job.get("job_id") or "")
        url = (job.get("official_url") or "").strip()

        if job_id:
            key = (company, job_id)
        elif url:
            key = ("url", url)
        else:
            key = (
                company,
                (job.get("title") or "").casefold(),
                (job.get("location") or "").casefold(),
            )

        if key in seen:
            continue

        seen.add(key)
        unique_jobs.append(job)

    return unique_jobs
