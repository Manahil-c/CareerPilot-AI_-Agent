"""
CareerPilot AI - AI Analysis Cache

Caches AI job analysis to avoid repeated LLM calls.

Features:
- Local JSON storage
- SHA256-based cache keys
- Job description change detection
- Model-specific caching
- Cache expiration
- Atomic file writes
- Corrupted cache handling
"""

import hashlib
import json
import os

from datetime import datetime, timedelta, timezone
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[3]

CACHE_DIR = PROJECT_ROOT / "data" / "ai_cache"

DEFAULT_TTL_HOURS = 168


def utc_now():
    """Return current UTC time."""
    return datetime.now(timezone.utc)


def generate_cache_key(
    description: str,
    model: str = "qwen2.5:3b",
    analyzer_version: str = "1",
) -> str:
    """Generate a cache key from analysis inputs."""

    if not isinstance(description, str):
        raise ValueError("Description must be a string.")

    payload = json.dumps(
        {
            "description": description,
            "model": model,
            "analyzer_version": analyzer_version,
        },
        sort_keys=True,
    )

    return hashlib.sha256(
        payload.encode("utf-8")
    ).hexdigest()


def get_cache_path(cache_key: str) -> Path:
    """Return the cache file path."""

    if (
        not isinstance(cache_key, str)
        or len(cache_key) != 64
        or any(c not in "0123456789abcdef" for c in cache_key)
    ):
        raise ValueError("Invalid cache key.")

    return CACHE_DIR / f"{cache_key}.json"


def save_ai_analysis(
    description: str,
    analysis: dict,
    model: str = "qwen2.5:3b",
    analyzer_version: str = "1",
) -> dict:
    """Save successful AI analysis."""

    if not isinstance(analysis, dict):
        raise ValueError("Analysis must be a dictionary.")

    if analysis.get("analysis_status") == "failed":
        raise ValueError("Failed analysis must not be cached.")

    cache_key = generate_cache_key(
        description,
        model,
        analyzer_version,
    )

    cache_path = get_cache_path(cache_key)

    CACHE_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    cached_at = utc_now().isoformat()

    payload = {
        "cache_key": cache_key,
        "cached_at": cached_at,
        "model": model,
        "analyzer_version": analyzer_version,
        "analysis": analysis,
    }

    temporary_path = cache_path.with_suffix(".tmp")

    try:
        temporary_path.write_text(
            json.dumps(
                payload,
                indent=2,
                ensure_ascii=False,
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
        "cache_key": cache_key,
        "cached_at": cached_at,
    }


def load_ai_analysis(
    description: str,
    model: str = "qwen2.5:3b",
    analyzer_version: str = "1",
    ttl_hours: int = DEFAULT_TTL_HOURS,
) -> dict:
    """Load previously cached AI analysis."""

    if type(ttl_hours) is not int or ttl_hours < 1:
        raise ValueError("ttl_hours must be positive.")

    cache_key = generate_cache_key(
        description,
        model,
        analyzer_version,
    )

    cache_path = get_cache_path(cache_key)

    if not cache_path.exists():
        return {
            "status": "miss",
            "analysis": None,
        }

    try:
        payload = json.loads(
            cache_path.read_text(encoding="utf-8")
        )

        if payload.get("cache_key") != cache_key:
            raise ValueError("Cache key mismatch.")

        cached_at = datetime.fromisoformat(
            payload["cached_at"]
        )

        if cached_at.tzinfo is None:
            raise ValueError("Missing timezone.")

        analysis = payload["analysis"]

        if not isinstance(analysis, dict):
            raise ValueError("Invalid cached analysis.")

        age = utc_now() - cached_at

        if age < timedelta(0):
            return {
                "status": "invalid",
                "analysis": None,
            }

        if age > timedelta(hours=ttl_hours):
            return {
                "status": "expired",
                "analysis": None,
            }

        return {
            "status": "hit",
            "analysis": analysis,
            "cached_at": payload["cached_at"],
        }

    except (
        OSError,
        ValueError,
        KeyError,
        TypeError,
        AttributeError,
    ):
        return {
            "status": "invalid",
            "analysis": None,
        }


def clear_ai_analysis(
    description: str,
    model: str = "qwen2.5:3b",
    analyzer_version: str = "1",
) -> bool:
    """Remove a cached AI analysis."""

    cache_key = generate_cache_key(
        description,
        model,
        analyzer_version,
    )

    cache_path = get_cache_path(cache_key)

    if cache_path.exists():
        cache_path.unlink()
        return True

    return False