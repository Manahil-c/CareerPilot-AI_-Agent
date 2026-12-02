from datetime import datetime, timezone

import httpx


GREENHOUSE_API = "https://boards-api.greenhouse.io/v1/boards"


def fetch_greenhouse_jobs(board_token: str) -> list[dict]:
    """
    Retrieve currently published jobs from a company's
    Greenhouse job board.
    """

    url = f"{GREENHOUSE_API}/{board_token}/jobs"

    response = httpx.get(
        url,
        params={"content": "true"},
        timeout=30.0,
        follow_redirects=True,
    )

    response.raise_for_status()

    data = response.json()

    verified_at = datetime.now(timezone.utc).isoformat()

    jobs = []

    for item in data.get("jobs", []):
        jobs.append(
            {
                "job_id": str(item["id"]),
                "source": "greenhouse",
                "board_token": board_token,
                "title": item.get("title"),
                "location": item.get("location", {}).get("name"),
                "official_url": item.get("absolute_url"),
                "description": item.get("content", ""),
                "updated_at": item.get("updated_at"),
                "last_verified_at": verified_at,
                "status": "published",
            }
        )

    return jobs
