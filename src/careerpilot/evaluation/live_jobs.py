import re
from html import unescape

from careerpilot.discovery.greenhouse import fetch_greenhouse_jobs
from careerpilot.discovery.shortlist import create_ai_shortlist
from careerpilot.services.job_extractor import extract_job
from careerpilot.services.profile_service import load_candidate_profile
from careerpilot.scoring.engine import calculate_technical_match


def clean_html(text: str) -> str:
    text = unescape(text or "")
    return re.sub(r"<[^>]+>", " ", text)


def evaluate_live_jobs(
    board_token: str,
    limit: int = 3,
) -> list[dict]:

    jobs = fetch_greenhouse_jobs(board_token)
    shortlist = create_ai_shortlist(jobs)

    candidate = load_candidate_profile()
    results = []

    for item in shortlist[:limit]:
        description = clean_html(item["description"])

        if not description.strip():
            continue

        try:
            extracted = extract_job(description)

            match = calculate_technical_match(
                candidate,
                extracted,
            )

            results.append({
                "title": item["title"],
                "location": item["location"],
                "seniority": item["seniority"],
                "official_url": item["official_url"],
                "published_status": item["status"],
                "last_verified_at": item["last_verified_at"],
                "technical_score": match["technical_score"],
                "matched_skills": match["matched_skills"],
                "partial_skills": match["partial_skills"],
                "missing_skills": match["missing_skills"],
                "remote_type": extracted.remote_type,
                "sponsorship": extracted.sponsorship,
            })

        except Exception as error:
            results.append({
                "title": item["title"],
                "error": str(error),
            })

    return results
