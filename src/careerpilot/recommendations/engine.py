"""
CareerPilot AI - International Job Recommendation Engine

Features:
- Automatic employer discovery
- Greenhouse and Lever job retrieval
- Job shortlisting
- Deduplication
- Preliminary CV matching
- Career-level ranking
- International eligibility assessment
- Sponsorship and relocation detection
- Published-vacancy verification
- Qwen AI analysis
- AI-adjusted ranking
- Application-page verification

All recommendations are preliminary.
"""

from careerpilot.ai.job_analyzer import analyze_job

from careerpilot.discovery.automatic_search import (
    search_all_sources,
)
from careerpilot.discovery.shortlist import (
    create_ai_shortlist,
)
from careerpilot.discovery.deduplication import (
    deduplicate_jobs,
)
from careerpilot.discovery.verification import (
    verify_jobs_against_snapshot,
)
from careerpilot.discovery.application_check import (
    check_application_page,
)

from careerpilot.ranking.preliminary import rank_jobs
from careerpilot.ranking.career_fit import apply_career_fit
from careerpilot.ranking.international import (
    rank_international_jobs,
)
from careerpilot.ranking.ai_ranking import rank_ai_jobs

from careerpilot.eligibility.remote import (
    classify_remote_eligibility,
)
from careerpilot.eligibility.sponsorship import (
    classify_sponsorship,
)


def recommend_jobs(
    candidate_country: str = "Pakistan",
    limit: int = 20,
    auto_discover: bool = True,
    max_new_employers: int = 3,
) -> dict:
    """
    Discover and recommend international job opportunities.

    Automatic discovery finds additional employer boards
    without requiring manual company configuration.

    All results remain preliminary.
    """

    # --------------------------------------------------
    # 1. Validate inputs
    # --------------------------------------------------

    if type(limit) is not int or not 1 <= limit <= 50:
        raise ValueError(
            "limit must be an integer between 1 and 50."
        )

    if (
        type(max_new_employers) is not int
        or not 0 <= max_new_employers <= 20
    ):
        raise ValueError(
            "max_new_employers must be between 0 and 20."
        )

    # --------------------------------------------------
    # 2. Discover jobs
    # --------------------------------------------------

    discovery_result = search_all_sources(
        auto_discover=auto_discover,
        max_new_employers=max_new_employers,
    )

    all_jobs = discovery_result.get("jobs", [])

    # --------------------------------------------------
    # 3. Shortlist relevant engineering jobs
    # --------------------------------------------------

    shortlisted_jobs = create_ai_shortlist(
        all_jobs
    )

    unique_jobs = deduplicate_jobs(
        shortlisted_jobs
    )

    # --------------------------------------------------
    # 4. Preliminary CV ranking
    # --------------------------------------------------

    preliminary_ranked = rank_jobs(
        unique_jobs
    )

    career_ranked = apply_career_fit(
        preliminary_ranked
    )

    # --------------------------------------------------
    # 5. Verify published vacancies
    # --------------------------------------------------

    verified_jobs = verify_jobs_against_snapshot(
        career_ranked,
        all_jobs,
    )

    # --------------------------------------------------
    # 6. International eligibility checks
    # --------------------------------------------------

    eligible_jobs = []

    for job in verified_jobs:

        if job.get("availability") not in ("published", "cached_unverified"):
            continue

        remote = classify_remote_eligibility(
            job,
            candidate_country,
        )

        sponsorship = classify_sponsorship(
            job
        )

        # Exclude explicit remote-location restrictions.
        if remote["eligibility"] == "restricted":
            continue

        enriched = job.copy()

        enriched["remote_eligibility"] = remote.get(
            "eligibility",
            "unknown",
        )

        enriched["remote_reason"] = remote.get(
            "reason",
            "",
        )

        enriched["sponsorship"] = sponsorship.get(
            "sponsorship_status",
            "unknown",
        )

        enriched["sponsorship_reason"] = sponsorship.get(
            "sponsorship_reason",
            "",
        )

        enriched["relocation_mentioned"] = sponsorship.get(
            "relocation_mentioned",
            False,
        )

        enriched["work_authorization_required"] = (
            sponsorship.get(
                "work_authorization_required",
                False,
            )
        )

        eligible_jobs.append(enriched)

    # --------------------------------------------------
    # 7. International ranking
    # --------------------------------------------------

    internationally_ranked = rank_international_jobs(
        eligible_jobs
    )

    # --------------------------------------------------
    # 8. Analyze selected jobs
    # --------------------------------------------------

    recommendations = []

    for job in internationally_ranked[:limit]:

        # ----------------------------------------------
        # Qwen AI job analysis
        # ----------------------------------------------

        try:
            ai_analysis = analyze_job(job)

        except Exception as error:
            ai_analysis = {
                "analysis_status": "failed",
                "error": str(error),
            }

        # ----------------------------------------------
        # AI-adjusted ranking
        # ----------------------------------------------

        ai_priority_score = job.get(
            "international_priority_score",
            0,
        )

        ai_ranking_status = "not_evaluated"
        ai_ranking_explanation = {}

        try:
            ai_ranked = rank_ai_jobs(
                [
                    {
                        **job,
                        "ai_analysis": ai_analysis,
                    }
                ]
            )

            if ai_ranked:
                ai_ranked_job = ai_ranked[0]

                ai_priority_score = ai_ranked_job.get(
                    "ai_priority_score",
                    ai_priority_score,
                )

                ai_ranking_status = ai_ranked_job.get(
                    "ai_ranking_status",
                    "unknown",
                )

                ai_ranking_explanation = ai_ranked_job.get(
                    "ai_ranking_explanation",
                    {},
                )

        except Exception as error:
            ai_ranking_status = "failed"

            ai_ranking_explanation = {
                "error": str(error),
            }

        # ----------------------------------------------
        # Application-page verification
        # ----------------------------------------------

        official_url = job.get("official_url")

        application = {
            "application_status": "unverified",
            "http_status": None,
            "checked_at": None,
            "reason": "Official application URL missing.",
        }

        if official_url:
            try:
                application = check_application_page(
                    official_url
                )

            except Exception as error:
                application = {
                    "application_status": "check_failed",
                    "http_status": None,
                    "checked_at": None,
                    "reason": str(error),
                }

        # ----------------------------------------------
        # Build recommendation
        # ----------------------------------------------

        recommendation = {

            # Basic information
            "company": job.get("company"),
            "title": job.get("title"),
            "location": job.get("location"),
            "seniority": job.get(
                "seniority",
                "unspecified",
            ),
            "official_url": official_url,

            # Discovery metadata
            "source": job.get("source"),
            "board_token": job.get("board_token"),
            "job_id": job.get("job_id"),

            # Career-fit ranking
            "career_fit_score": job.get(
                "career_fit_score",
                0,
            ),

            "matched_skills_by_level": job.get(
                "matched_skills_by_level",
                {},
            ),

            "profile_skills_not_mentioned": job.get(
                "profile_skills_not_mentioned",
                [],
            ),

            "career_fit_explanation": job.get(
                "career_fit_explanation",
                "",
            ),

            # International ranking
            "international_priority_score": job.get(
                "international_priority_score",
                0,
            ),

            # AI analysis
            "ai_analysis": ai_analysis,

            "ai_priority_score": ai_priority_score,

            "ai_ranking_status": ai_ranking_status,

            "ai_ranking_explanation": (
                ai_ranking_explanation
            ),

            # Remote eligibility
            "remote_eligibility": job.get(
                "remote_eligibility",
                "unknown",
            ),

            "remote_reason": job.get(
                "remote_reason",
                "",
            ),

            # Sponsorship and relocation
            "sponsorship": job.get(
                "sponsorship",
                "unknown",
            ),

            "sponsorship_reason": job.get(
                "sponsorship_reason",
                "",
            ),

            "relocation_mentioned": job.get(
                "relocation_mentioned",
                False,
            ),

            "work_authorization_required": job.get(
                "work_authorization_required",
                False,
            ),

            # Published-vacancy verification
            "availability": job.get(
                "availability",
                "unverified",
            ),

            "availability_reason": job.get(
                "availability_reason",
                "",
            ),

            "availability_checked_at": job.get(
                "availability_checked_at"
            ),

            # Application-page verification
            "application_status": application.get(
                "application_status",
                "unknown",
            ),

            "application_http_status": application.get(
                "http_status"
            ),

            "application_checked_at": application.get(
                "checked_at"
            ),

            "application_reason": application.get(
                "reason",
                "",
            ),
        }

        recommendations.append(recommendation)

    # --------------------------------------------------
    # 9. Sort by AI-adjusted priority
    # --------------------------------------------------

    def safe_priority(job: dict) -> float:
        value = job.get("ai_priority_score")

        if isinstance(value, (int, float)) and not isinstance(
            value, bool
        ):
            return float(value)

        return float("-inf")

    recommendations.sort(
        key=safe_priority,
        reverse=True,
    )

    # --------------------------------------------------
    # 10. Return response
    # --------------------------------------------------

    return {
        "total_discovered": discovery_result.get(
            "total_jobs",
            0,
        ),

        "total_shortlisted": len(shortlisted_jobs),

        "total_verified": sum(
            1
            for job in verified_jobs
            if job.get("availability") == "published"
        ),

        "total_recommended": len(recommendations),

        "automatic_discovery_enabled": auto_discover,

        "sources": discovery_result.get(
            "sources",
            [],
        ),

        "recommendations": recommendations,

        "errors": discovery_result.get(
            "errors",
            [],
        ),

        "note": (
            "These are preliminary job recommendations. "
            "Published status confirms that a vacancy "
            "appeared on a public employer job board "
            "during the latest retrieval. "
            "Application form detection does not guarantee "
            "successful submission. "
            "Remote eligibility, sponsorship, relocation "
            "and technical suitability require further "
            "verification. AI ranking points are not "
            "hiring probabilities."
        ),
    }
