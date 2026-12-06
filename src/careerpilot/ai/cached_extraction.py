"""
CareerPilot AI - Cached Job Requirement Extraction

Caches only AI-generated job requirements.
Candidate-specific matching remains separate.
"""

import logging

from careerpilot.ai.ai_provider import AIProviderManager

from careerpilot.ai.analysis_cache import (
    load_ai_analysis,
    save_ai_analysis,
)


logger = logging.getLogger(__name__)

ANALYZER_VERSION = "job-requirements-v1"


def generate_cached_job_requirements(prompt: str) -> dict:
    """
    Return cached requirements or call an AI provider.

    The cache key includes the complete extraction prompt,
    model name, and analyzer version.
    """

    if not isinstance(prompt, str) or not prompt.strip():
        raise ValueError("Prompt must be a non-empty string.")

    manager = AIProviderManager()

    # Check caches in configured provider order.
    for provider in manager.providers:

        try:
            model = manager.get_model_name(provider)

            cache = load_ai_analysis(
                description=prompt,
                model=f"{provider}:{model}",
                analyzer_version=ANALYZER_VERSION,
            )

            if cache["status"] == "hit":
                logger.info(
                    "AI extraction cache hit: %s",
                    provider,
                )

                return cache["analysis"]

        except (ValueError, OSError) as error:
            logger.warning(
                "AI cache lookup failed: %s",
                error,
            )

    # No valid cached extraction was found.
    response = manager.generate_json_with_metadata(prompt)

    result = response["result"]
    provider = response["provider"]
    model = response["model"]

    if not isinstance(result, dict):
        raise ValueError("AI extraction must return a dictionary.")

    # Cache successful extractions only.
    try:
        save_ai_analysis(
            description=prompt,
            analysis=result,
            model=f"{provider}:{model}",
            analyzer_version=ANALYZER_VERSION,
        )

    except (ValueError, OSError, TypeError) as error:
        logger.warning(
            "AI extraction cache write failed: %s",
            error,
        )

    return result