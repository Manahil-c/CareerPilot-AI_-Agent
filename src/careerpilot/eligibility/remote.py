import re
from html import unescape


def clean_text(text: str) -> str:
    """Clean HTML and normalize text."""

    text = unescape(text or "")
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"\s+", " ", text)

    return text.casefold().strip()


def classify_remote_eligibility(
    job: dict,
    candidate_country: str,
) -> dict:
    """
    Classify preliminary remote-work eligibility.

    This does not verify work authorization,
    visa sponsorship, or relocation availability.
    """

    title = clean_text(job.get("title") or "")
    location = clean_text(job.get("location") or "")
    description = clean_text(job.get("description") or "")

    text = f"{title} {location} {description}"

    country = candidate_country.casefold().strip()

    country_aliases = {
        "usa": "united states",
        "us": "united states",
        "uk": "united kingdom",
    }

    normalized_country = country_aliases.get(
        country,
        country,
    )

    # Explicit country restrictions
    country_restrictions = {
        "united states": [
            r"\bus only\b",
            r"\busa only\b",
            r"\bunited states only\b",
            r"\bremote within the united states\b",
            r"\bremote within the us\b",
            r"\bremote in the united states only\b",
            r"\bmust reside in the united states\b",
            r"\bmust be based in the united states\b",
        ],
        "united kingdom": [
            r"\buk only\b",
            r"\bunited kingdom only\b",
            r"\bremote within the uk\b",
            r"\bremote within the united kingdom\b",
            r"\bmust reside in the uk\b",
            r"\bmust be based in the uk\b",
        ],
        "canada": [
            r"\bcanada only\b",
            r"\bremote within canada\b",
            r"\bmust reside in canada\b",
            r"\bmust be based in canada\b",
        ],
        "european union": [
            r"\beu only\b",
            r"\beu residents only\b",
            r"\bremote within the eu\b",
            r"\bmust reside in the eu\b",
        ],
    }

    # Check explicit restrictions first
    for restricted_country, patterns in country_restrictions.items():

        if any(re.search(pattern, text) for pattern in patterns):

            if normalized_country == restricted_country:
                return {
                    "eligibility": "potentially_eligible",
                    "reason": (
                        f"Remote work is restricted to "
                        f"{restricted_country}. Candidate location "
                        "appears compatible, but employer requirements "
                        "still need verification."
                    ),
                }

            return {
                "eligibility": "restricted",
                "reason": (
                    f"Remote work is restricted to "
                    f"{restricted_country}. Candidate is based "
                    f"in {candidate_country}."
                ),
            }

    # Regional remote opportunities
    regional_patterns = {
        "EMEA": [
            r"\bremote emea\b",
            r"\bemea remote\b",
            r"\bremote within emea\b",
        ],
        "AMER": [
            r"\bremote amer\b",
            r"\bamer remote\b",
            r"\bremote within amer\b",
        ],
        "APAC": [
            r"\bremote apac\b",
            r"\bapac remote\b",
            r"\bremote within apac\b",
        ],
    }

    for region, patterns in regional_patterns.items():

        if any(re.search(pattern, text) for pattern in patterns):
            return {
                "eligibility": "needs_verification",
                "reason": (
                    f"Job specifies {region} remote eligibility. "
                    "Employer-approved countries must be verified."
                ),
            }

    # Worldwide remote opportunities
    worldwide_patterns = [
        r"\bremote worldwide\b",
        r"\bworldwide remote\b",
        r"\bglobal remote\b",
        r"\bglobally remote\b",
        r"\bwork from anywhere\b",
        r"\bremote globally\b",
        r"\bhome based worldwide\b",
        r"\bhome based\s*-\s*worldwide\b",
        r"\bhome-based worldwide\b",
        r"\bhome-based\s*-\s*worldwide\b",
        r"\bwork remotely worldwide\b",
        r"\bfully remote worldwide\b",
    ]

    if any(re.search(pattern, text) for pattern in worldwide_patterns):
        return {
            "eligibility": "potentially_eligible",
            "reason": (
                "Worldwide remote wording detected. "
                "Employer-specific country restrictions "
                "and work authorization still require verification."
            ),
        }

    # Other remote opportunities
    if re.search(r"\bremote\b", text):
        return {
            "eligibility": "needs_verification",
            "reason": (
                "Remote work is mentioned, but eligible "
                "countries are not confirmed."
            ),
        }

    return {
        "eligibility": "unknown",
        "reason": (
            "No clear remote-work eligibility information found. "
            "Check work authorization, sponsorship, "
            "and relocation opportunities separately."
        ),
    }