"""
CareerPilot AI - Job Result Cache

Stores job listings locally to reduce repeated API requests.

Features:
- JSON-based storage
- Per-employer caching
- Cache expiration
- UTC timestamps
- Automatic refresh support
- Safe handling of corrupted cache files

Cached listings are not considered freshly verified.
"""

import json
import re
import os

from datetime import datetime, timezone, timedelta
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[3]

CACHE_DIR = PROJECT_ROOT / "data" / "job_cache"

DEFAULT_TTL_MINUTES = 60


def utc_now():
    """Return the current UTC time."""

    return datetime.now(timezone.utc)


def get_cache_path(
    platform: str,
    board_token: str,
) -> Path:
    """Generate a safe cache filename."""

    if platform not in {"greenhouse", "lever"}:
        raise ValueError("Unsupported recruitment platform.")

    if not re.fullmatch(
        r"[A-Za-z0-9_-]+",
        board_token,
    ):
        raise ValueError("Invalid board token.")

    filename = (
        f"{platform}_{board_token.lower()}.json"
    )

    return CACHE_DIR / filename


def save_job_cache(
    platform: str,
    board_token: str,
    jobs: list[dict],
) -> dict:
    """Save job listings for one employer."""

    if not isinstance(jobs, list):
        raise ValueError("Jobs must be a list.")

    cache_path = get_cache_path(
        platform,
        board_token,
    )

    CACHE_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    checked_at = utc_now().isoformat()

    payload = {
        "platform": platform,
        "board_token": board_token,
        "cached_at": checked_at,
        "total_jobs": len(jobs),
        "jobs": jobs,
    }

    temporary_path = cache_path.with_suffix(".tmp")

    try:
        temporary_path.write_text(
            json.dumps(
                payload,
                indent=2,
                ensure_ascii=False,
                default=str,
            ),
            encoding="utf-8",
        )

        os.replace(
            temporary_path,
            cache_path,
        )

    finally:
        if temporary_path.exists():
            temporary_path.unlink()

    return {
        "saved": True,
        "total_jobs": len(jobs),
        "cached_at": checked_at,
    }


def load_job_cache(
    platform: str,
    board_token: str,
    ttl_minutes: int = DEFAULT_TTL_MINUTES,
) -> dict:
    """
    Load cached job listings.

    Returns a cache status:
    - hit
    - miss
    - expired
    - invalid

    Expired listings are not returned as fresh results.
    """

    if (
        type(ttl_minutes) is not int
        or ttl_minutes < 1
    ):
        raise ValueError(
            "ttl_minutes must be a positive integer."
        )

    cache_path = get_cache_path(
        platform,
        board_token,
    )

    if not cache_path.exists():
        return {
            "status": "miss",
            "jobs": [],
            "cached_at": None,
        }

    try:
        payload = json.loads(
            cache_path.read_text(
                encoding="utf-8"
            )
        )

        if not isinstance(payload, dict):
            raise ValueError("Invalid cache format.")

        if (
            payload.get("platform") != platform
            or payload.get("board_token", "").lower()
            != board_token.lower()
        ):
            raise ValueError("Cache source mismatch.")

        cached_at = datetime.fromisoformat(
            payload["cached_at"]
        )

        if cached_at.tzinfo is None:
            raise ValueError("Timezone missing.")

        jobs = payload["jobs"]

        if not isinstance(jobs, list):
            raise ValueError("Invalid jobs list.")

        age = utc_now() - cached_at

        if age < timedelta(0):
            return {
                "status": "invalid",
                "jobs": [],
                "cached_at": payload["cached_at"],
            }

        if age > timedelta(minutes=ttl_minutes):
            return {
                "status": "expired",
                "jobs": [],
                "cached_at": payload["cached_at"],
            }

        return {
            "status": "hit",
            "jobs": jobs,
            "cached_at": payload["cached_at"],
        }

    except (
        OSError,
        ValueError,
        KeyError,
        TypeError,
        json.JSONDecodeError,
    ):
        return {
            "status": "invalid",
            "jobs": [],
            "cached_at": None,
        }


def clear_job_cache(
    platform: str,
    board_token: str,
) -> bool:
    """Remove one employer's cached job listings."""

    cache_path = get_cache_path(
        platform,
        board_token,
    )

    if cache_path.exists():
        cache_path.unlink()
        return True

    return False