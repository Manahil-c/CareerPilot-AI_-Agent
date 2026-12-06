import re
from urllib.parse import urlparse

from careerpilot.discovery.greenhouse import fetch_greenhouse_jobs
from careerpilot.discovery.lever import fetch_lever_jobs


SUPPORTED_PLATFORMS = {
    "greenhouse",
    "lever",
}


def detect_recruitment_platform(url: str) -> dict | None:
    """
    Identify supported recruitment platforms
    from public career-page URLs.

    Only recognized recruitment hosts are accepted.
    """

    if not isinstance(url, str):
        return None

    url = url.strip()

    if not url:
        return None

    parsed = urlparse(url)

    if parsed.scheme != "https":
        return None

    hostname = (parsed.hostname or "").lower()

    path_parts = [
        part
        for part in parsed.path.split("/")
        if part
    ]

    platform = None
    board_token = None

    # Greenhouse career pages
    if hostname in {
        "boards.greenhouse.io",
        "job-boards.greenhouse.io",
    }:
        if path_parts:
            platform = "greenhouse"
            board_token = path_parts[0]

    # Lever career pages
    elif hostname == "jobs.lever.co":
        if path_parts:
            platform = "lever"
            board_token = path_parts[0]

    if not platform or not board_token:
        return None

    # Validate the extracted identifier.
    if not re.fullmatch(
        r"[A-Za-z0-9_-]+",
        board_token,
    ):
        return None

    return {
        "platform": platform,
        "board_token": board_token,
        "source_url": url,
    }


def verify_employer_source(source: dict) -> dict:
    """
    Verify that a detected public recruitment board
    can return published job listings.

    A valid board is not proof that every application
    remains open.
    """

    platform = source.get("platform")
    board_token = source.get("board_token")

    if platform not in SUPPORTED_PLATFORMS:
        return {
            **source,
            "verified": False,
            "jobs_found": 0,
            "error": "Unsupported recruitment platform.",
        }

    if not isinstance(board_token, str) or not re.fullmatch(
        r"[A-Za-z0-9_-]+",
        board_token,
    ):
        return {
            **source,
            "verified": False,
            "jobs_found": 0,
            "error": "Invalid recruitment board identifier.",
        }

    try:
        if platform == "greenhouse":
            jobs = fetch_greenhouse_jobs(board_token)

        else:
            jobs = fetch_lever_jobs(board_token)

        return {
            **source,
            "verified": True,
            "jobs_found": len(jobs),
            "error": None,
        }

    except Exception as error:
        return {
            **source,
            "verified": False,
            "jobs_found": 0,
            "error": str(error),
        }


def discover_employers(
    career_urls: list[str],
    verify: bool = False,
) -> list[dict]:
    """
    Detect supported recruitment boards from
    discovered career URLs.

    The URLs must be supplied by an authorized
    discovery source.

    verify=False avoids network requests.
    """

    employers = []
    seen = set()

    for url in career_urls:
        source = detect_recruitment_platform(url)

        if source is None:
            continue

        key = (
            source["platform"],
            source["board_token"].lower(),
        )

        if key in seen:
                continue

        seen.add(key)

        if verify:
                source = verify_employer_source(source)

        employers.append(source)

    return employers