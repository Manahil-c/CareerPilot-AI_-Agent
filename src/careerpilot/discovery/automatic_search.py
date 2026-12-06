"""
CareerPilot AI - Unified Automatic Job Discovery

Features:
- Configured Greenhouse employers
- Configured Lever employers
- Automatically discovered employers
- Employer-source caching
- Job-result caching
- Cache expiration
- Source-level error handling
- Deduplication

Cached jobs are not considered freshly verified.
"""

from datetime import datetime, timezone

from careerpilot.discovery.companies import COMPANY_BOARDS
from careerpilot.discovery.greenhouse import fetch_greenhouse_jobs
from careerpilot.discovery.lever import fetch_lever_jobs
from careerpilot.discovery.deduplication import deduplicate_jobs

from careerpilot.discovery.web_discovery import (
    discover_career_sources,
)

from careerpilot.discovery.employer_cache import (
    get_cached_employers,
    save_employer_cache,
)

from careerpilot.discovery.job_cache import (
    load_job_cache,
    save_job_cache,
)


LEVER_BOARDS = {}

DEFAULT_CACHE_TTL = 60


def search_all_sources(
    auto_discover: bool = False,
    max_new_employers: int = 5,
    use_cache: bool = True,
    cache_ttl_minutes: int = DEFAULT_CACHE_TTL,
) -> dict:
    """
    Retrieve jobs from configured, cached and newly
    discovered employer recruitment boards.

    A cache hit avoids another employer API request.

    Cached results retain their original retrieval time.
    """

    if (
        type(max_new_employers) is not int
        or not 0 <= max_new_employers <= 20
    ):
        raise ValueError(
            "max_new_employers must be between 0 and 20."
        )

    if (
        type(cache_ttl_minutes) is not int
        or cache_ttl_minutes < 1
    ):
        raise ValueError(
            "cache_ttl_minutes must be a positive integer."
        )

    all_jobs = []
    errors = []
    source_results = []
    newly_verified = []

    checked_at = datetime.now(
        timezone.utc
    ).isoformat()

    sources = {}

    cache_hits = 0
    cache_misses = 0
    api_requests = 0

    # -----------------------------------------------
    # 1. Configured Greenhouse employers
    # -----------------------------------------------

    for company, token in COMPANY_BOARDS.items():

        key = ("greenhouse", token.lower())

        sources[key] = {
            "company": company,
            "platform": "greenhouse",
            "board_token": token,
            "discovered": False,
            "cached": False,
        }

    # -----------------------------------------------
    # 2. Configured Lever employers
    # -----------------------------------------------

    for company, token in LEVER_BOARDS.items():

        key = ("lever", token.lower())

        sources[key] = {
            "company": company,
            "platform": "lever",
            "board_token": token,
            "discovered": False,
            "cached": False,
        }

    # -----------------------------------------------
    # 3. Previously verified employer sources
    # -----------------------------------------------

    cached_employers = get_cached_employers(
        verified_only=True
    )

    for employer in cached_employers:

        platform = employer["platform"]
        token = employer["board_token"]

        if (
            platform == "lever"
            and token.lower() == "leverdemo"
        ):
            continue

        key = (platform, token.lower())

        if key in sources:
            continue

        sources[key] = {
            "company": employer.get("company") or token,
            "platform": platform,
            "board_token": token,
            "discovered": False,
            "cached": True,
        }

    # -----------------------------------------------
    # 4. Automatic employer discovery
    # -----------------------------------------------

    if auto_discover and max_new_employers > 0:

        discovery = discover_career_sources(
            queries=[
                "site:job-boards.greenhouse.io DevOps Engineer",
                "site:job-boards.greenhouse.io Site Reliability Engineer",
                "site:jobs.lever.co Platform Engineer",
            ],
            max_results_per_query=5,
            verify=False,
        )

        errors.extend(
            discovery.get("errors", [])
        )

        added = 0

        for employer in discovery.get("employers", []):

            if added >= max_new_employers:
                break

            platform = employer["platform"]
            token = employer["board_token"]

            if (
                platform == "lever"
                and token.lower() == "leverdemo"
            ):
                continue

            key = (platform, token.lower())

            if key in sources:
                continue

            sources[key] = {
                "company": token,
                "platform": platform,
                "board_token": token,
                "discovered": True,
                "cached": False,
            }

            added += 1

    # -----------------------------------------------
    # 5. Retrieve jobs using cache or official API
    # -----------------------------------------------

    for source in sources.values():

        company = source["company"]
        platform = source["platform"]
        token = source["board_token"]

        jobs = []
        cache_status = "disabled"
        source_checked_at = None
        retrieved_from_api = False

        try:

            if use_cache:

                cached_result = load_job_cache(
                    platform,
                    token,
                    ttl_minutes=cache_ttl_minutes,
                )

                cache_status = cached_result["status"]

                if cache_status == "hit":

                    jobs = cached_result["jobs"]

                    source_checked_at = cached_result[
                        "cached_at"
                    ]

                    cache_hits += 1

                else:
                    cache_misses += 1

            # Fetch from the official recruitment API
            # when no valid cached result is available.

            if not use_cache or cache_status != "hit":

                api_requests += 1

                if platform == "greenhouse":

                    jobs = fetch_greenhouse_jobs(token)

                elif platform == "lever":

                    jobs = fetch_lever_jobs(
                        token,
                        company,
                    )

                else:
                    continue

                retrieved_from_api = True

                source_checked_at = datetime.now(
                    timezone.utc
                ).isoformat()

                if use_cache:

                    try:
                        save_job_cache(
                            platform,
                            token,
                            jobs,
                        )

                    except Exception as error:

                        errors.append({
                            "type": "job_cache_write",
                            "company": company,
                            "error": str(error),
                        })

            # ---------------------------------------
            # 6. Normalize job metadata
            # ---------------------------------------

            normalized_jobs = []

            for original_job in jobs:

                if not isinstance(original_job, dict):
                    continue

                job = original_job.copy()

                job["company"] = company
                job["source"] = platform
                job["board_token"] = token

                job["job_cache_status"] = (
                    "cached"
                    if cache_status == "hit"
                    else "fresh"
                )

                job["source_checked_at"] = (
                    source_checked_at
                )

                normalized_jobs.append(job)

            all_jobs.extend(normalized_jobs)

            source_results.append({
                "company": company,
                "source": platform,
                "jobs_found": len(normalized_jobs),
                "discovered_automatically": (
                    source["discovered"]
                ),
                "loaded_from_cache": (
                    source["cached"]
                ),
                "job_cache_status": (
                    "hit"
                    if cache_status == "hit"
                    else "fresh"
                ),
                "source_checked_at": source_checked_at,
                "status": "success",
            })

            # Only a successful official API request
            # establishes current board accessibility.

            if retrieved_from_api and (
                source["discovered"]
                or source["cached"]
            ):

                newly_verified.append({
                    "company": company,
                    "platform": platform,
                    "board_token": token,
                    "verified": True,
                })

        except Exception as error:

            errors.append({
                "type": "job_source",
                "company": company,
                "platform": platform,
                "board_token": token,
                "error": str(error),
            })

    # -----------------------------------------------
    # 7. Save newly verified employer sources
    # -----------------------------------------------

    if newly_verified:

        try:
            save_employer_cache(
                newly_verified
            )

        except Exception as error:

            errors.append({
                "type": "employer_cache_write",
                "error": str(error),
            })

    # -----------------------------------------------
    # 8. Deduplicate combined job records
    # -----------------------------------------------

    unique_jobs = deduplicate_jobs(
        all_jobs
    )

    # -----------------------------------------------
    # 9. Return discovery results
    # -----------------------------------------------

    return {
        "total_jobs": len(unique_jobs),
        "jobs": unique_jobs,
        "sources": source_results,
        "errors": errors,
        "checked_at": checked_at,

        "automatic_discovery_enabled": (
            auto_discover
        ),

        "cached_employers_loaded": len(
            cached_employers
        ),

        "new_employers_verified": len(
            newly_verified
        ),

        "job_cache_enabled": use_cache,
        "job_cache_hits": cache_hits,
        "job_cache_misses": cache_misses,
        "job_api_requests": api_requests,

        "note": (
            "Fresh records were retrieved from public "
            "employer APIs. Cached records reflect an "
            "earlier retrieval and require fresh "
            "verification before being described as "
            "currently available."
        ),
    }