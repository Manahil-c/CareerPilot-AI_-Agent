"""
CareerPilot AI - Automatic Web Discovery.

Discover public Greenhouse and Lever recruitment boards.
Search results are discovery leads, not verified vacancies.
"""

from urllib.parse import urlparse

from ddgs import DDGS

from careerpilot.discovery.employer_discovery import (
    detect_recruitment_platform,
    verify_employer_source,
)


SEARCH_QUERIES = [
    "site:job-boards.greenhouse.io DevOps Engineer",
    "site:job-boards.greenhouse.io Site Reliability Engineer",
    "site:job-boards.greenhouse.io Platform Engineer",
    "site:job-boards.greenhouse.io Infrastructure Engineer",
    "site:job-boards.greenhouse.io AI Automation Engineer",
    "site:jobs.lever.co Cloud Engineer",
    "site:jobs.lever.co DevOps Engineer",
    "site:jobs.lever.co Site Reliability Engineer",
    "site:jobs.lever.co AI Platform Engineer",
]


ALLOWED_HOSTS = {
    "boards.greenhouse.io",
    "job-boards.greenhouse.io",
    "jobs.lever.co",
}


def clean_search_url(url: str) -> str:
    """Clean and validate recruitment-page URLs."""

    if not isinstance(url, str):
        return ""

    cleaned = url.strip().strip("[]'\" ")

    try:
        parsed = urlparse(cleaned)
        hostname = (parsed.hostname or "").lower()

    except ValueError:
        return ""

    if parsed.scheme != "https":
        return ""

    if hostname not in ALLOWED_HOSTS:
        return ""

    return cleaned


def _search_with_status(
    query: str,
    max_results: int = 5,
) -> dict:
    """Search career pages and preserve search errors."""

    if not isinstance(query, str) or not query.strip():
        return {
            "results": [],
            "error": "Search query is empty.",
        }

    if type(max_results) is not int:
        return {
            "results": [],
            "error": "max_results must be an integer.",
        }

    max_results = max(1, min(max_results, 10))

    try:
        with DDGS() as search:
            raw_results = search.text(
                query,
                backend="bing",
                max_results=max_results,
            )

        results = []

        for item in raw_results or []:

            if not isinstance(item, dict):
                continue

            url = clean_search_url(
                item.get("href", "")
            )

            if not url:
                continue

            results.append({
                "title": item.get("title", ""),
                "url": url,
                "snippet": item.get("body", ""),
            })

        return {
            "results": results,
            "error": None,
        }

    except Exception as error:
        return {
            "results": [],
            "error": (
                f"{type(error).__name__}: {error}"
            ),
        }


def search_career_pages(
    query: str,
    max_results: int = 5,
)   -> list[dict]:
    """
    """"""
    Return career-page search results.

    For error reporting, use discover_career_sources().
    """

    outcome = _search_with_status(
        query,
        max_results,
    )

    return outcome["results"]


def discover_career_sources(
    queries: list[str] | None = None,
    max_results_per_query: int = 5,
    verify: bool = False,
) -> dict:
    """
    Discover Greenhouse and Lever employer boards.

    Preserve successful results even when some queries fail.
    """

    if queries is None:
        queries = SEARCH_QUERIES

    employers = []
    errors = []
    seen = set()

    successful_queries = 0
    failed_queries = 0

    for query in queries:

        outcome = _search_with_status(
            query,
            max_results=max_results_per_query,
        )

        if outcome["error"]:
            failed_queries += 1

            errors.append({
                "type": "web_search",
                "query": query,
                "error": outcome["error"],
            })

            continue

        successful_queries += 1

        for item in outcome["results"]:

            source = detect_recruitment_platform(
                item["url"]
            )

            if source is None:
                continue

            key = (
                source["platform"],
                source["board_token"].lower(),
            )

            if key in seen:
                continue

            seen.add(key)

            source["search_title"] = item["title"]
            source["search_query"] = query

            if verify:
                source = verify_employer_source(
                    source
                )

                if not source.get("verified", False):
                    errors.append({
                        "type": "board_verification",
                        "platform": source["platform"],
                        "board_token": source["board_token"],
                        "error": source.get("error"),
                    })

            employers.append(source)

    return {
        "employers_discovered": len(employers),
        "employers": employers,
        "successful_queries": successful_queries,
        "failed_queries": failed_queries,
        "errors": errors,
    }