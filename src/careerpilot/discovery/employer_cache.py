"""
CareerPilot AI - Employer Source Cache

Stores discovered recruitment boards locally.

This cache stores employer board identifiers,
not personal candidate information or API keys.
"""

import json
import re
from datetime import datetime, timezone
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[3]

CACHE_FILE = (
    PROJECT_ROOT / "data" / "employer_sources.json"
)

SUPPORTED_PLATFORMS = {
    "greenhouse",
    "lever",
}


def _validate_source(source: dict) -> dict | None:
    """Validate an employer source before caching it."""

    if not isinstance(source, dict):
        return None

    platform = source.get("platform")
    board_token = source.get("board_token")

    if platform not in SUPPORTED_PLATFORMS:
        return None

    if not isinstance(board_token, str):
        return None

    if not re.fullmatch(
        r"[A-Za-z0-9_-]+",
        board_token,
    ):
        return None

    return {
        "platform": platform,
        "board_token": board_token,
        "company": source.get("company") or board_token,
        "source_url": source.get("source_url"),
        "verified": bool(source.get("verified", False)),
    }


def load_employer_cache() -> list[dict]:
    """Load previously saved employer sources."""

    if not CACHE_FILE.exists():
        return []

    try:
        data = json.loads(
            CACHE_FILE.read_text(encoding="utf-8")
        )

        if not isinstance(data, list):
            return []

        valid_sources = []

        for source in data:
            validated = _validate_source(source)

            if validated:
                valid_sources.append(validated)

        return valid_sources

    except (OSError, json.JSONDecodeError):
        return []


def save_employer_cache(
    employers: list[dict],
) -> int:
    """
    Merge new employer sources with the existing cache.

    Returns the number of unique saved sources.
    """

    existing = load_employer_cache()

    combined = existing + employers

    unique = {}

    for source in combined:
        validated = _validate_source(source)

        if not validated:
            continue

        key = (
            validated["platform"],
            validated["board_token"].lower(),
        )

        # Preserve verified status if either record is verified.
        if key in unique:
            validated["verified"] = (
                unique[key]["verified"]
                or validated["verified"]
            )

        unique[key] = validated

    CACHE_FILE.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    CACHE_FILE.write_text(
        json.dumps(
            list(unique.values()),
            indent=2,
        ),
        encoding="utf-8",
    )

    return len(unique)


def get_cached_employers(
    verified_only: bool = True,
) -> list[dict]:
    """Return cached employer sources."""

    employers = load_employer_cache()

    if verified_only:
        return [
            employer
            for employer in employers
            if employer["verified"]
        ]

    return employers