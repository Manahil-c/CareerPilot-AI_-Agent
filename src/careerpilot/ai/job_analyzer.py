import json
import re
from html import unescape

from careerpilot.ai.cached_extraction import generate_cached_job_requirements

from careerpilot.services.profile_service import load_candidate_profile


MODEL = "qwen2.5:3b"


SKILL_ALIASES = {
    "ci/cd pipelines": "ci/cd",
    "continuous integration": "ci/cd",
    "continuous delivery": "ci/cd",
    "continuous deployment": "ci/cd",
    "iac": "infrastructure as code",
    "infrastructure as code (iac)": "infrastructure as code",
    "k8s": "kubernetes",
    "amazon web services": "aws",
    "microsoft azure": "azure",
    "gitops tools": "gitops",
    "linux servers": "linux",
}


KNOWN_TECHNICAL_SKILLS = {
    "aws",
    "azure",
    "gcp",
    "terraform",
    "bicep",
    "linux",
    "python",
    "bash",
    "powershell",
    "docker",
    "kubernetes",
    "aks",
    "eks",
    "helm",
    "argo cd",
    "gitops",
    "ci/cd",
    "github actions",
    "gitlab ci",
    "jenkins",
    "ansible",
    "prometheus",
    "grafana",
    "elasticsearch",
    "postgresql",
    "mongodb",
    "mysql",
    "snowflake",
    "azure functions",
    "rest apis",
    "infrastructure as code",
    "observability",
    "monitoring",
    "cloud infrastructure automation",
    "et l",
    "etl pipelines",
    "rag",
    "langgraph",
    "mcp",
    "llmops",
}


def normalize_skill(skill):
    normalized = re.sub(
        r"\s+",
        " ",
        str(skill).strip()
    ).casefold()

    return SKILL_ALIASES.get(normalized, normalized)


def clean_description(description):
    text = unescape(str(description or ""))
    text = re.sub(r"<[^>]+>", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def skill_has_evidence(skill, description):
    normalized = normalize_skill(skill)
    terms = {normalized}

    for alias, canonical in SKILL_ALIASES.items():
        if canonical == normalized:
            terms.add(alias)

    text = clean_description(description).casefold()

    for term in terms:
        pattern = r"(?<!\w)" + re.escape(term) + r"(?!\w)"
        if re.search(pattern, text):
            return True

    return False


# --------------------------------------------------
# EXPERIENCE EXTRACTION
# --------------------------------------------------

def extract_years(text):
    """
    Extract minimum stated years of experience.

    Examples:
    - Minimum 3 years experience
    - At least 5 years
    - 3+ years
    - 3-5 years
    - Three years
    - 2.5 years

    Returns float or None.
    """

    if not text:
        return None

    text = str(text).lower().strip()

    number_words = {
        "one": "1",
        "two": "2",
        "three": "3",
        "four": "4",
        "five": "5",
        "six": "6",
        "seven": "7",
        "eight": "8",
        "nine": "9",
        "ten": "10",
        "eleven": "11",
        "twelve": "12",
        "fifteen": "15",
        "twenty": "20",
    }

    for word, number in number_words.items():
        text = re.sub(
            rf"\b{word}\b",
            number,
            text
        )

    patterns = [
        r"\b(\d+(?:\.\d+)?)\s*(?:-|–|—|to)\s*\d+(?:\.\d+)?\s*(?:years?|yrs?)\b",
        r"\b(\d+(?:\.\d+)?)\s*\+?\s*(?:years?|yrs?)\b",
    ]

    for pattern in patterns:
        match = re.search(pattern, text)
        if match:
            return float(match.group(1))

    return None


# --------------------------------------------------
# EXPERIENCE FALLBACK
# --------------------------------------------------

def detect_experience_requirement(description):
    """
    Detect experience requirements directly from job text
    when the AI model fails to extract them.

    Only checks sentences containing experience-related
    language to reduce false matches.
    """

    text = clean_description(description)

    sentences = re.split(r"(?<=[.!?])\s+", text)

    for sentence in sentences:
        lower = sentence.lower()

        if not re.search(
            r"\b(experience|experienced|professional background)\b",
            lower
        ):
            continue

        years = extract_years(sentence)

        if years is not None:
            return sentence.strip()

    return "unknown"


# --------------------------------------------------
# CLEAN AI LIST OUTPUT
# --------------------------------------------------

def clean_list(value):
    if not isinstance(value, list):
        return []

    results = []
    seen = set()

    for item in value:
        if not isinstance(item, str):
            continue

        skill = item.strip()

        if not skill:
            continue

        normalized = normalize_skill(skill)

        if normalized not in seen:
            results.append(skill)
            seen.add(normalized)

    return results


# --------------------------------------------------
# MAIN JOB ANALYZER
# --------------------------------------------------

def analyze_job(job: dict) -> dict:

    candidate = load_candidate_profile()

    description = clean_description(
        job.get("description", "")
    )

    prompt = f"""
You are a technical job requirements extraction assistant.

Extract requirements from the job description.

JOB TITLE:
{job.get("title", "")}

JOB DESCRIPTION:
{description[:12000]}

RULES:

Extract only explicitly stated requirements.

Separate required and preferred technical skills.

Technical skills must be concise technology names.

Do not put responsibilities into technical skill lists.

Do not classify mentorship or collaboration as technical skills.

Do not classify remote work as a technical skill.

Separate professional experience requirements.

Separate educational qualifications.

Separate communication and interpersonal skills.

Do not invent technologies.

Do not evaluate the candidate.

Do not assume developing skills represent expertise.

If years of experience are not stated, use "unknown".

When experience is stated, preserve the original
experience requirement wording.

Return valid JSON only.

JSON STRUCTURE:

{{
    "required_skills": [],
    "preferred_skills": [],
    "professional_experience_requirements": [],
    "qualifications": [],
    "soft_skills": [],
    "experience_requirement": "unknown"
}}
"""

    extracted = generate_cached_job_requirements(prompt)

    if not isinstance(extracted, dict):
        raise ValueError(
            "AI response must be a JSON object."
        )

    raw_required = clean_list(
        extracted.get("required_skills", [])
    )

    raw_preferred = clean_list(
        extracted.get("preferred_skills", [])
    )

    professional_experience = clean_list(
        extracted.get(
            "professional_experience_requirements",
            []
        )
    )

    qualifications = clean_list(
        extracted.get("qualifications", [])
    )

    soft_skills = clean_list(
        extracted.get("soft_skills", [])
    )

    profile_skills = {
        "strong": candidate.skills.strong,
        "working": candidate.skills.working,
        "developing": candidate.skills.developing,
    }

    skill_lookup = {}

    for level, skills in profile_skills.items():
        for skill in skills:
            normalized = normalize_skill(skill)

            if normalized not in skill_lookup:
                skill_lookup[normalized] = level

    allowed_skills = (
        KNOWN_TECHNICAL_SKILLS
        | set(skill_lookup.keys())
    )

    def filter_technical_skills(skills):
        accepted = []
        review = []

        for skill in skills:
            normalized = normalize_skill(skill)

            if normalized in allowed_skills:
                accepted.append(skill)
            else:
                review.append(skill)

        return accepted, review

    required, required_review = filter_technical_skills(
        raw_required
    )

    preferred, preferred_review = filter_technical_skills(
        raw_preferred
    )

    required_names = {
        normalize_skill(skill)
        for skill in required
    }

    preferred = [
        skill
        for skill in preferred
        if normalize_skill(skill) not in required_names
    ]

    unverified_required = [
        skill
        for skill in required
        if not skill_has_evidence(skill, description)
    ]

    unverified_preferred = [
        skill
        for skill in preferred
        if not skill_has_evidence(skill, description)
    ]

    matched = {
        "strong": [],
        "working": [],
        "developing": [],
    }

    missing_required = []
    matched_preferred = []
    missing_preferred = []

    for skill in required:
        normalized = normalize_skill(skill)
        level = skill_lookup.get(normalized)

        if level:
            matched[level].append(skill)
        else:
            missing_required.append(skill)

    for skill in preferred:
        normalized = normalize_skill(skill)
        level = skill_lookup.get(normalized)

        if level:
            matched_preferred.append({
                "skill": skill,
                "level": level,
            })
        else:
            missing_preferred.append(skill)

    # --------------------------------------------------
    # EXPERIENCE ASSESSMENT WITH FALLBACK
    # --------------------------------------------------

    experience_text = str(
        extracted.get("experience_requirement")
        or "unknown"
    )

    required_years = extract_years(experience_text)

    # If AI missed experience, check original description.
    if required_years is None:
        fallback_text = detect_experience_requirement(
            description
        )

        fallback_years = extract_years(fallback_text)

        if fallback_years is not None:
            experience_text = fallback_text
            required_years = fallback_years

    if required_years is None:
        experience_assessment = "unknown"
        experience_gap = None

    elif candidate.years_of_experience >= required_years:
        experience_assessment = "meets_stated_years"
        experience_gap = 0

    else:
        experience_assessment = "below_stated_years"
        experience_gap = round(
            required_years - candidate.years_of_experience,
            2
        )

    return {
        "required_skills": required,
        "preferred_skills": preferred,
        "matched_skills_by_level": matched,
        "missing_required_skills": missing_required,
        "matched_preferred_skills": matched_preferred,
        "missing_preferred_skills": missing_preferred,
        "unverified_required_skills": unverified_required,
        "unverified_preferred_skills": unverified_preferred,
        "professional_experience_requirements": professional_experience,
        "qualifications": qualifications,
        "soft_skills": soft_skills,
        "technical_requirements_for_review": required_review + preferred_review,
        "experience_requirement": experience_text,
        "candidate_experience_years": candidate.years_of_experience,
        "experience_assessment": experience_assessment,
        "experience_gap_years": experience_gap,
        "analysis_status": "preliminary",
    }