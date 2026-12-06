from datetime import datetime, timezone

from careerpilot.discovery.greenhouse import fetch_greenhouse_jobs


def verify_jobs_against_snapshot(
    jobs: list[dict],
    published_jobs: list[dict],
) -> list[dict]:
    """
    Verify multiple jobs against a freshly retrieved
    company job-board snapshot.

    No additional API calls are made here.
    """

    checked_at = datetime.now(timezone.utc).isoformat()

    published_lookup = {
        (
            item.get("board_token"),
            str(item.get("job_id")),
        ): item
        for item in published_jobs
    }

    results = []

    for job in jobs:
        enriched = job.copy()

        board_token = job.get("board_token")
        job_id = str(job.get("job_id") or "")

        if not board_token or not job_id:
            availability = "unverified"
            reason = "Missing board token or job ID."

        else:
            key = (board_token, job_id)

            published = published_lookup.get(key)

            if published:
                availability = "published"
                reason = (
                    "Vacancy is present in the latest "
                    "company job-board snapshot."
                )

                enriched["official_url"] = published.get(
                    "official_url"
                )

            else:
                availability = "not_listed"
                reason = (
                    "Vacancy was not found in the "
                    "latest company job-board snapshot."
                )

        enriched["availability"] = availability
        enriched["availability_reason"] = reason
        enriched["availability_checked_at"] = checked_at

        results.append(enriched)

    return results


def verify_job_availability(job: dict) -> dict:
    """
    Verify one vacancy against a fresh company board.

    Kept for compatibility with existing CareerPilot code.
    """

    board_token = job.get("board_token")

    if not board_token or not job.get("job_id"):
        return {
            "availability": "unverified",
            "reason": "Missing board token or job ID.",
        }

    try:
        published_jobs = fetch_greenhouse_jobs(board_token)

        verified = verify_jobs_against_snapshot(
            [job],
            published_jobs,
        )[0]

        return {
            "availability": verified["availability"],
            "reason": verified["availability_reason"],
            "checked_at": verified["availability_checked_at"],
            "official_url": verified.get("official_url"),
        }

    except Exception as error:
        return {
            "availability": "unverified",
            "reason": str(error),
        }