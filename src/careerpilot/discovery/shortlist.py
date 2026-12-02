from careerpilot.discovery.seniority import add_seniority


# Cloud, DevOps, SRE and related engineering roles
ENGINEERING_TERMS = [
    "engineer",
    "developer",
    "devops",
    "sre",
    "site reliability",
    "infrastructure",
    "platform",
    "automation",
    "systems",
    "reliability",
    "operations",
    "technical support",
    "technical escalation",
    "cloud",
    "data pipeline",
    "etl",
    "terraform",
    "observability",
    "deployment",
    "ci/cd",
]


# AI and career-transition opportunities
AI_CAREER_KEYWORDS = [
    "ai automation",
    "ai devops",
    "ai platform",
    "ai infrastructure",
    "ai cloud",
    "ai operations",
    "ai reliability",
    "genai devops",
    "llmops",
    "mlops",
    "agentic ai",
    "agentic automation",
    "ai workflow automation",
    "intelligent automation",
    "genai automation",
    "ai integration",
    "ai systems",
    "ai solutions engineer",
    "ai agent developer",
    "ai site reliability",
    "ai platform sre",
    "ml infrastructure",
    "ai deployment",
    "model serving",
    "inference platform",
    "ai observability",
]


# Unrelated job categories
EXCLUDED_TERMS = [
    "product manager",
    "project manager",
    "program manager",
    "finance",
    "fp&a",
    "sales",
    "marketing",
    "recruiter",
    "talent acquisition",
    "research scientist",
    "research manager",
    "design manager",
    "director",
    "vice president",
]


def create_shortlist(jobs: list[dict]) -> list[dict]:
    shortlisted = []

    for job in jobs:
        title = (job.get("title") or "").casefold()

        if any(term in title for term in EXCLUDED_TERMS):
            continue

        if any(term in title for term in ENGINEERING_TERMS):
            shortlisted.append(job.copy())

    return add_seniority(shortlisted)


def create_ai_shortlist(jobs: list[dict]) -> list[dict]:
    shortlisted = create_shortlist(jobs)

    existing_ids = {
        job.get("job_id")
        for job in shortlisted
    }

    for job in jobs:
        title = (job.get("title") or "").casefold()

        if any(term in title for term in EXCLUDED_TERMS):
            continue

        if any(term in title for term in AI_CAREER_KEYWORDS):
            if job.get("job_id") not in existing_ids:
                candidate = job.copy()
                shortlisted.append(candidate)
                existing_ids.add(job.get("job_id"))

    return add_seniority(shortlisted)

EXCLUDED_TERMS.extend([
    "engineering manager",
    "engineering compensation",
    "legal operations",
    "developer engagement",
    "developer advocate",
    "product management",
    "group product",
    "support manager",
    "research engineer",
    "applied scientist",
    "compensation partner",
    "business operations",
    "gtm strategy",
    "audit manager",
])

EXCLUDED_TERMS.extend([
    "manager i,",
    "manager ii,",
    "manager 2,",
    "manager,",
    "business systems analyst",
    "frontend engineer",
    "technology partner",
    "developer advocacy",
])
