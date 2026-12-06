from datetime import datetime, timezone
from html import unescape
import re

import httpx


LEVER_API = "https://api.lever.co/v0/postings"


def clean_html(text: str) -> str:
    """Convert HTML job descriptions into plain text."""

    text = unescape(text or "")
    text = re.sub(r"<[^>]+>", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def fetch_lever_jobs(
    company_slug: str,
    company_name: str | None = None,
) -> list[dict]:
    """
    Retrieve publicly published vacancies from a Lever board.

    company_slug: Employer's Lever site identifier.
    company_name: Optional display name.

    Published does not guarantee applications are open.
    """

    if not re.fullmatch(r"[A-Za-z0-9_-]+", company_slug):
        raise ValueError("Invalid Lever company slug.")

    url = f"{LEVER_API}/{company_slug}"

    response = httpx.get(
        url,
        params={"mode": "json"},
        timeout=30.0,
        follow_redirects=True,
    )

    response.raise_for_status()

    data = response.json()

    if not isinstance(data, list):
        raise ValueError(
            "Unexpected Lever API response format."
        )

    checked_at = datetime.now(
        timezone.utc
    ).isoformat()

    jobs = []

    for item in data:
        job_id = item.get("id")
        title = item.get("text")

        if not job_id or not title:
            continue

        categories = item.get("categories") or {}

        description = (
            item.get("descriptionPlain")
            or clean_html(item.get("description") or "")
        )

        additional = (
            item.get("additionalPlain")
            or clean_html(item.get("additional") or "")
        )

        full_description = "\n\n".join(
            part
            for part in [description, additional]
            if part
        )

        created_at = item.get("createdAt")
        posted_at = None

        if isinstance(created_at, (int, float)):
            posted_at = datetime.fromtimestamp(
                created_at / 1000,
                timezone.utc,
            ).isoformat()

        jobs.append({
            "job_id": str(job_id),
            "source": "lever",
            "board_token": company_slug,
            "company": company_name or company_slug,
            "title": title,
            "location": categories.get("location"),
            "workplace_type": item.get("workplaceType"),
            "employment_type": categories.get("commitment"),
            "official_url": (
                item.get("hostedUrl")
                or item.get("applyUrl")
            ),
            "application_url": item.get("applyUrl"),
            "description": full_description,
            "posted_at": posted_at,
            "updated_at": None,
            "last_verified_at": checked_at,
            "status": "published",
        })

    return jobs