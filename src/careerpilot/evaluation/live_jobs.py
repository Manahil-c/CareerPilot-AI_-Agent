"""
CareerPilot AI - Live Job Evaluation

Discovers Greenhouse vacancies and evaluates:
- Technical skills
- Experience requirements
- Remote-work eligibility
- Sponsorship signals

All assessments are preliminary.
"""

import re
from html import unescape

from careerpilot.discovery.greenhouse import fetch_greenhouse_jobs
from careerpilot.discovery.job_filter import filter_relevant_jobs
from careerpilot.services.job_extractor import extract_job
from careerpilot.services.profile_service import load_candidate_profile
from careerpilot.scoring.engine import assess_job_fit


def clean_html(text: str) -> str:
    """Convert HTML job descriptions into readable text."""

    text = unescape(text or "")
    text = re.sub(r"<[^>]+>", " ", text)

    return re.sub(r"\s+", " ", text).strip()


def evaluate_live_jobs(
    board_token: str,
    limit: int = 3,
) -> list[dict]:
    """
    Retrieve and assess shortlisted Greenhouse jobs.

    A published job is not necessarily accepting applications.
    """

    jobs = fetch_greenhouse_jobs(board_token)

    shortlist = filter_relevant_jobs(jobs)

    candidate = load_candidate_profile()

    results = []

    for item in shortlist[:limit]:

        description = clean_html(
            item.get("description", "")
        )

        if not description:
            continue

        try:

            extracted = extract_job(description)

            # Preserve authoritative Greenhouse metadata.
            extracted.title = item.get("title") or extracted.title
            extracted.company = item.get("company") or extracted.company
            extracted.location = item.get("location") or extracted.location

            assessment = assess_job_fit(
                candidate,
                extracted,
            )

            results.append({
                "job_id": item.get("job_id"),
                "title": extracted.title,
                "company": extracted.company,
                "location": extracted.location,
                "seniority": item.get("seniority"),
                "official_url": item.get("official_url"),
                "published_status": item.get("status"),
                "last_verified_at": item.get("last_verified_at"),
                "technical_match": assessment["technical_match"],
                "experience_match": assessment["experience_match"],
                "eligibility": assessment["eligibility"],
                "assessment_status": "preliminary",
            })

        except Exception as error:

            results.append({
                "job_id": item.get("job_id"),
                "title": item.get("title"),
                "official_url": item.get("official_url"),
                "assessment_status": "error",
                "error": str(error),
            })

    return results