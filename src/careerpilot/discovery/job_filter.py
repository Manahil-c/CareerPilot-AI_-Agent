# CareerPilot AI
# Candidate-focused job discovery filter


ROLE_CATEGORIES = {

    "P1_STRONG_MATCH": [
        "devops engineer",
        "cloud engineer",
        "cloud infrastructure engineer",
        "cloud operations engineer",
        "cloud automation engineer",
        "cloud support engineer",
        "cloud systems engineer",
        "cloud reliability engineer",
        "site reliability engineer",
        "site reliability",
        "sre engineer",
        "production engineer",
        "production support engineer",
        "infrastructure engineer",
        "infrastructure operations engineer",
        "infrastructure automation engineer",
        "linux engineer",
        "linux systems engineer",
        "systems engineer",
        "systems administrator",
        "cloud administrator",
        "operations engineer",
        "technical operations engineer",
        "monitoring engineer",
        "observability engineer",
        "reliability engineer",
    ],

    "P2_RELATED_ENGINEERING": [
        "platform engineer",
        "cloud platform engineer",
        "platform operations engineer",
        "platform automation engineer",
        "developer platform engineer",
        "developer productivity engineer",
        "infrastructure software engineer",
        "infrastructure developer",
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
        "cloud consultant",
        "devops consultant",
        "cloud infrastructure consultant",
        "cloud solutions engineer",
        "professional services engineer",
        "technical solutions engineer",
        "customer reliability engineer",
        "data platform engineer",
        "cloud data engineer",
        "data infrastructure engineer",
        "data pipeline engineer",
        "data integration engineer",
        "etl engineer",
        "snowflake engineer",
    ],

    "P3_CAREER_TRANSITION": [
        "ai platform engineer",
        "ai infrastructure engineer",
        "ai devops engineer",
        "ai operations engineer",
        "ai reliability engineer",
        "ai systems engineer",
        "agentic ai engineer",
        "agentic systems engineer",
        "ai automation engineer",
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
    "research scientist",
    "research manager",
    "design manager",
    "art director",
    "data scientist",
]


def classify_job(job: dict) -> dict | None:

    title = (job.get("title") or "").casefold()

    # Exclude unrelated professions.
    if any(
        excluded in title
        for excluded in EXCLUDED_TITLES
    ):
        return None

    # Check strongest career alignment first.
    for category, keywords in ROLE_CATEGORIES.items():

        if any(
            keyword in title
            for keyword in keywords
        ):
            result = job.copy()

            result["career_category"] = category

            return result

    return None


def filter_relevant_jobs(jobs: list[dict]) -> list[dict]:

    relevant_jobs = []

    for job in jobs:

        classified = classify_job(job)

        if classified is not None:
            relevant_jobs.append(classified)

    priority_order = {
        "P1_STRONG_MATCH": 1,
        "P2_RELATED_ENGINEERING": 2,
        "P3_CAREER_TRANSITION": 3,
    }

    relevant_jobs.sort(
        key=lambda job: priority_order.get(
            job["career_category"],
            99
        )
    )

    return relevant_jobs
