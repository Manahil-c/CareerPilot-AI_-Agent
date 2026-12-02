from careerpilot.discovery.multi_company import fetch_all_company_jobs
from careerpilot.discovery.shortlist import create_ai_shortlist
from careerpilot.discovery.deduplication import deduplicate_jobs

from careerpilot.ranking.preliminary import rank_jobs
from careerpilot.ranking.career_fit import apply_career_fit
from careerpilot.ranking.international import rank_international_jobs

from careerpilot.eligibility.remote import classify_remote_eligibility
from careerpilot.eligibility.sponsorship import classify_sponsorship


def recommend_jobs(
    candidate_country: str = "Pakistan",
    limit: int = 20,
) -> dict:

    # Retrieve published jobs from configured company boards.
    result = fetch_all_company_jobs()

    # Shortlist and rank by technical and career relevance.
    shortlisted = create_ai_shortlist(result["jobs"])
    unique = deduplicate_jobs(shortlisted)
    ranked = rank_jobs(unique)
    career_ranked = apply_career_fit(ranked)

    # Add preliminary international eligibility evidence.
    eligible_jobs = []

    for job in career_ranked:
        remote = classify_remote_eligibility(
            job,
            candidate_country,
        )

        sponsorship = classify_sponsorship(job)

        enriched = job.copy()

        enriched["remote_eligibility"] = remote["eligibility"]
        enriched["remote_reason"] = remote["reason"]

        enriched["sponsorship"] = sponsorship["sponsorship_status"]
        enriched["relocation_mentioned"] = sponsorship[
            "relocation_mentioned"
        ]
        enriched["work_authorization_required"] = sponsorship[
            "work_authorization_required"
        ]

        # Exclude explicit remote-location restrictions.
        if remote["eligibility"] == "restricted":
            continue

        eligible_jobs.append(enriched)

    # Rank all remaining jobs by international priorities.
    internationally_ranked = rank_international_jobs(
        eligible_jobs
    )

    recommendations = []

    for job in internationally_ranked[:limit]:
        recommendations.append({
            "company": job["company"],
            "title": job["title"],
            "location": job["location"],
            "seniority": job["seniority"],
            "official_url": job["official_url"],
            "career_fit_score": job["career_fit_score"],
            "international_priority_score": job[
                "international_priority_score"
            ],
            "remote_eligibility": job["remote_eligibility"],
            "remote_reason": job["remote_reason"],
            "sponsorship": job["sponsorship"],
            "relocation_mentioned": job["relocation_mentioned"],
            "work_authorization_required": job[
                "work_authorization_required"
            ],
            "published_status": job["status"],
            "last_verified_at": job["last_verified_at"],
        })

    return {
        "total_discovered": result["total_jobs"],
        "total_shortlisted": len(shortlisted),
        "recommendations": recommendations,
        "errors": result["errors"],
        "note": (
            "These are preliminary job recommendations. "
            "Technical fit, work authorization, sponsorship, "
            "and application availability require further verification."
        ),
    }