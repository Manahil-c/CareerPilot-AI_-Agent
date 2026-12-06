"""
CareerPilot AI - Vacancy Verification

Distinguishes between:
- Freshly retrieved employer listings
- Cached employer listings
- Jobs missing from fresh listings
- Jobs that cannot be verified

Cached records are not proof of current availability.
"""

from datetime import datetime, timezone

from careerpilot.discovery.greenhouse import (
    fetch_greenhouse_jobs,
)

from careerpilot.discovery.lever import (
    fetch_lever_jobs,
)


def utc_now():
    """Return the current UTC timestamp."""

    return datetime.now(timezone.utc).isoformat()


def verify_jobs_against_snapshot(
    jobs: list[dict],
    published_jobs: list[dict],
) -> list[dict]:
    """
    Verify jobs against supplied employer-board records.

    Fresh records can establish published status.

    Cached records are labeled cached_unverified.

    This function does not make network requests.
    """

    published_lookup = {}

    for item in published_jobs:

        if not isinstance(item, dict):
            continue

        platform = item.get("source") or "greenhouse"
        board_token = item.get("board_token")
        job_id = item.get("job_id")

        if not board_token or job_id is None:
            continue

        key = (
            str(platform).lower(),
            str(board_token).lower(),
            str(job_id),
        )

        published_lookup[key] = item

    # Track which board snapshots are available
    # and whether they came from a cache.
    board_snapshots = {}

    for item in published_jobs:

        if not isinstance(item, dict):
            continue

        platform = item.get("source") or "greenhouse"
        token = item.get("board_token")

        if not token:
            continue

        key = (
            str(platform).lower(),
            str(token).lower(),
        )

        status = item.get(
                "job_cache_status",
            "fresh",
        )

        if status == "cached":
            board_snapshots.setdefault(key, "cached")
        else:
            board_snapshots[key] = "fresh"

    results = []

    for job in jobs:

        enriched = job.copy()

        platform = str(
            job.get("source") or "greenhouse"
        ).lower()

        board_token = job.get("board_token")
        job_id = job.get("job_id")

        availability = "unverified"
        reason = "Verification information unavailable."
        checked_at = None

        if not board_token or job_id is None:

            reason = "Missing board token or job ID."

        else:

            board_key = (
                platform,
                str(board_token).lower(),
            )

            job_key = (
                platform,
                str(board_token).lower(),
                str(job_id),
            )

            published = published_lookup.get(job_key)

            snapshot_status = board_snapshots.get(
                board_key
            )

            if published:

                cache_status = published.get(
                    "job_cache_status",
                    "fresh",
                )

                checked_at = published.get(
                    "source_checked_at"
                )

                if cache_status == "cached":

                    availability = "cached_unverified"

                    reason = (
                        "Vacancy was present in an earlier "
                        "employer-board snapshot. "
                        "Current availability has not "
                        "been rechecked."
                    )

                else:

                    availability = "published"

                    reason = (
                        "Vacancy was present in a freshly "
                        "retrieved employer-board snapshot."
                    )

                    if not checked_at:
                        checked_at = utc_now()

                official_url = published.get(
                    "official_url"
                )

                if official_url:
                    enriched["official_url"] = official_url

            elif snapshot_status == "fresh":

                availability = "not_listed"

                checked_at = utc_now()

                reason = (
                    "Vacancy was not found in the "
                    "fresh employer-board snapshot."
                )

            elif snapshot_status == "cached":

                availability = "unverified"

                reason = (
                    "Vacancy was not found in cached "
                    "records. A fresh check is required."
                )

            else:

                reason = (
                    "No usable employer-board snapshot "
                    "was available for verification."
                )

        enriched["availability"] = availability

        enriched["availability_reason"] = reason

        enriched["availability_checked_at"] = checked_at

        results.append(enriched)

    return results


def verify_job_availability(job: dict) -> dict:
    """
    Check one vacancy using a fresh employer API request.

    Supports Greenhouse and Lever.

    An API failure produces unverified status.
    """

    platform = str(
        job.get("source") or "greenhouse"
    ).lower()

    board_token = job.get("board_token")
    job_id = job.get("job_id")

    if not board_token or job_id is None:

        return {
            "availability": "unverified",
            "reason": "Missing board token or job ID.",
            "checked_at": None,
        }

    try:

        if platform == "greenhouse":

            published_jobs = fetch_greenhouse_jobs(
                board_token
            )

        elif platform == "lever":

            published_jobs = fetch_lever_jobs(
                board_token,
                job.get("company"),
            )

        else:

            return {
                "availability": "unverified",
                "reason": "Unsupported recruitment platform.",
                "checked_at": None,
            }

        checked_at = utc_now()

        # Normalize the fresh records.
        normalized = []

        for item in published_jobs:

            record = item.copy()

            record["source"] = platform
            record["board_token"] = board_token

            record["job_cache_status"] = "fresh"

            record["source_checked_at"] = checked_at

            normalized.append(record)

        verified = verify_jobs_against_snapshot(
            [job],
            normalized,
        )[0]

        return {
            "availability": verified["availability"],
            "reason": verified["availability_reason"],
            "checked_at": verified[
                "availability_checked_at"
            ],
            "official_url": verified.get(
                "official_url"
            ),
        }

    except Exception as error:

        return {
            "availability": "unverified",
            "reason": str(error),
            "checked_at": None,
        }
