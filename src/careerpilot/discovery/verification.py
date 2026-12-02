from datetime import datetime, timezone

from careerpilot.discovery.greenhouse import fetch_greenhouse_jobs


def verify_job_availability(job: dict) -> dict:
    board_token = job.get("board_token")
    job_id = str(job.get("job_id") or "")

    if not board_token or not job_id:
        return {
            "availability": "unverified",
            "reason": "Missing company board token or job ID.",
        }

    try:
        published_jobs = fetch_greenhouse_jobs(board_token)

        matching_job = next(
            (
                item for item in published_jobs
                if str(item.get("job_id")) == job_id
            ),
            None,
        )

        checked_at = datetime.now(timezone.utc).isoformat()

        if matching_job:
            return {
                "availability": "published",
                "reason": "Job is still listed on the company job board.",
                "checked_at": checked_at,
                "official_url": matching_job.get("official_url"),
            }

        return {
            "availability": "not_listed",
            "reason": "Job was not found in the latest company board listing.",
            "checked_at": checked_at,
        }

    except Exception as error:
        return {
            "availability": "unverified",
            "reason": str(error),
        }
