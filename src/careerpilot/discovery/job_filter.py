"""
CareerPilot AI - Career-Focused Job Filter

Features:
- Prioritize Cloud, DevOps, SRE, and Platform roles
- Include relevant AI Infrastructure opportunities
- Reduce unrelated engineering roles
- Consider seniority when prioritizing jobs
- Preserve international opportunities
- Preserve original job metadata
"""

import re


ROLE_CATEGORIES = {
    "P1_STRONG_MATCH": [
        "devops engineer",
        "cloud engineer",
        "cloud infrastructure engineer",
        "cloud operations engineer",
        "cloud automation engineer",
        "cloud support engineer",
        "cloud reliability engineer",
        "site reliability engineer",
        "site reliability",
        "sre engineer",
        "production engineer",
        "production support engineer",
        "infrastructure engineer",
        "infrastructure automation engineer",
        "linux engineer",
        "linux systems engineer",
        "cloud administrator",
        "observability engineer",
        "monitoring engineer",
        "reliability engineer",
        "systems reliability engineer",
    ],

    "P2_RELATED_ENGINEERING": [
        "platform engineer",
        "cloud platform engineer",
        "platform operations engineer",
        "developer platform engineer",
        "developer productivity engineer",
        "terraform engineer",
        "infrastructure as code engineer",
        "build engineer",
        "release engineer",
        "deployment engineer",
        "ci/cd engineer",
        "automation engineer",
        "systems automation engineer",
        "cloud integration engineer",
        "cloud migration engineer",
        "devops consultant",
        "cloud consultant",
        "cloud solutions engineer",
        "customer reliability engineer",
        "data platform engineer",
        "cloud data engineer",
        "data infrastructure engineer",
        "data pipeline engineer",
        "etl engineer",
        "snowflake engineer",
        "systems engineer - ci",
        "systems engineer - database platform",
    ],

    "P3_CAREER_TRANSITION": [
        "ai platform engineer",
        "ai infrastructure engineer",
        "ai devops engineer",
        "ai operations engineer",
        "ai reliability engineer",
        "ai automation engineer",
        "agentic ai engineer",
        "llmops engineer",
        "mlops engineer",
        "ml platform engineer",
        "machine learning infrastructure engineer",
        "model serving engineer",
        "inference platform engineer",
        "genai platform engineer",
        "genai infrastructure engineer",
        "devsecops engineer",
        "cloud security engineer",
        "security automation engineer",
        "security platform engineer",
        "finops engineer",
        "cloud cost optimization engineer",
    ],
}


EXCLUDED_TITLES = [
    "product manager",
    "project manager",
    "program manager",
    "engineering manager",
    "cloud engineering manager",
    "site reliability engineering manager",
    "observability engineering manager",
    "director",
    "vice president",
    "head of engineering",
    "people systems engineer",
    "hardware systems engineer",
    "hardware engineer",
    "network operations engineer",
    "network engineer",
    "network services engineer",
    "data center operations engineer",
    "rack integration",
    "embedded systems engineer",
    "desktop linux",
    "ios engineer",
    "frontend engineer",
    "product designer",
    "data scientist",
    "research scientist",
    "research manager",
    "finance analyst",
    "financial analyst",
    "fp&a",
    "account executive",
    "sales manager",
    "sales director",
    "marketing manager",
    "recruiter",
    "talent acquisition",
    "human resources",
    "art director",
]


SENIORITY_PENALTIES = {
    "principal": 4,
    "distinguished": 5,
    "staff": 3,
    "senior": 1,
    "lead": 2,
    "manager": 4,
    "director": 5,
}


CATEGORY_PRIORITY = {
    "P1_STRONG_MATCH": 1,
    "P2_RELATED_ENGINEERING": 2,
    "P3_CAREER_TRANSITION": 3,
}


def normalize_title(title: str) -> str:
    """Normalize job titles for consistent matching."""

    return re.sub(
        r"\s+",
        " ",
        str(title or "").casefold(),
    ).strip()


def detect_seniority(title: str) -> dict:
    """
    Identify seniority indicators.

    Senior jobs are deprioritized, not automatically
    rejected.
    """

    normalized = normalize_title(title)

    for keyword, penalty in sorted(
        SENIORITY_PENALTIES.items(),
        key=lambda item: item[1],
        reverse=True,
    ):
        if re.search(
            rf"\b{re.escape(keyword)}\b",
            normalized,
        ):
            return {
                "level": keyword,
                "penalty": penalty,
            }

    return {
        "level": "unspecified",
        "penalty": 0,
    }


def classify_job(job: dict) -> dict | None:
    """
    Classify a job based on career relevance.

    Title relevance is preliminary and does not
    establish technical suitability.
    """

    title = normalize_title(job.get("title", ""))

    if not title:
        return None

    # Exclude clearly unrelated positions.

    if any(
        excluded in title
        for excluded in EXCLUDED_TITLES
    ):
        return None

    # Check career categories.

    for category, keywords in ROLE_CATEGORIES.items():

        if any(
            keyword in title
            for keyword in keywords
        ):

            result = job.copy()

            result["career_category"] = category

            seniority = detect_seniority(title)

            result["seniority_level"] = (
                seniority["level"]
            )

            result["seniority_penalty"] = (
                seniority["penalty"]
            )

            result["career_priority"] = (
                CATEGORY_PRIORITY[category]
            )

            return result

    return None


def filter_relevant_jobs(jobs: list[dict]) -> list[dict]:
    """
    Filter and prioritize career-relevant jobs.

    Technical, experience, and eligibility assessments
    happen separately.
    """

    relevant_jobs = []

    for job in jobs:
        classified = classify_job(job)

        if classified is not None:
            relevant_jobs.append(classified)

    relevant_jobs.sort(
        key=lambda job: (
            job["career_priority"],
            job["seniority_penalty"],
            normalize_title(job.get("title", "")),
        )
    )

    return relevant_jobs