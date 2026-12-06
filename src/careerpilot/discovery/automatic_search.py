"""
CareerPilot AI - Unified Automatic Job Discovery

Combines:
- Configured Greenhouse employers
- Configured Lever employers
- Cached verified employers
- Automatically discovered employers

New employer sources are cached only after
their public recruitment API responds successfully.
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


LEVER_BOARDS = {}


def search_all_sources(
    auto_discover: bool = False,
    max_new_employers: int = 5,
) -> dict:
    """
    Search configured, cached and newly discovered employers.

    Cached employers are reused even if web search fails.

    Results are preliminary published job records.
    """

    if type(max_new_employers) is not int:
        raise ValueError(
            "max_new_employers must be an integer."
        )

    if not 0 <= max_new_employers <= 20:
        raise ValueError(
            "max_new_employers must be between 0 and 20."
        )

    all_jobs = []
    errors = []
    source_results = []

    checked_at = datetime.now(
        timezone.utc
    ).isoformat()

    sources = {}

    # 1. Add configured Greenhouse employers.
    for company, token in COMPANY_BOARDS.items():

        key = ("greenhouse", token.lower())

        sources[key] = {
            "company": company,
            "platform": "greenhouse",
            "board_token": token,
            "discovered": False,
            "cached": False,
        }

    # 2. Add configured Lever employers.
    for company, token in LEVER_BOARDS.items():

        key = ("lever", token.lower())

        sources[key] = {
            "company": company,
            "platform": "lever",
            "board_token": token,
            "discovered": False,
            "cached": False,
        }

    # 3. Load previously verified employers.
    cached_employers = get_cached_employers(
        verified_only=True
    )

    for employer in cached_employers:

        platform = employer["platform"]
        token = employer["board_token"]

        # Exclude demonstration boards.
        if platform == "lever" and token.lower() == "leverdemo":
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

    # 4. Discover additional employers.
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

            if platform == "lever" and token.lower() == "leverdemo":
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

    # 5. Retrieve jobs from all employer sources.
    newly_verified = []

    for source in sources.values():

        company = source["company"]
        platform = source["platform"]
        token = source["board_token"]

        try:

            if platform == "greenhouse":

                jobs = fetch_greenhouse_jobs(token)

                for job in jobs:
                    job["company"] = company
                    job["source"] = "greenhouse"
                    job["board_token"] = token

            elif platform == "lever":

                jobs = fetch_lever_jobs(
                    token,
                    company,
                )

            else:
                continue

            all_jobs.extend(jobs)

            source_results.append({
                "company": company,
                "source": platform,
                "jobs_found": len(jobs),
                "discovered_automatically": source["discovered"],
                "loaded_from_cache": source["cached"],
                "status": "success",
            })

            # A successful API response verifies board access,
            # not individual application availability.
            if source["discovered"] or source["cached"]:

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

    # 6. Save successfully accessed discovered sources.
    cache_error = None

    if newly_verified:

        try:
            save_employer_cache(newly_verified)

        except Exception as error:

            cache_error = str(error)

            errors.append({
                "type": "cache_write",
                "error": cache_error,
            })

    # 7. Deduplicate combined vacancies.
    unique_jobs = deduplicate_jobs(all_jobs)

    return {
        "total_jobs": len(unique_jobs),
        "jobs": unique_jobs,
        "sources": source_results,
        "errors": errors,
        "checked_at": checked_at,
        "automatic_discovery_enabled": auto_discover,
        "cached_employers_loaded": len(cached_employers),
        "new_employers_verified": len(newly_verified),
    }