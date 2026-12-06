"""
CareerPilot AI - AI Cache Regression Tests

Tests:
1. Saving and loading AI analysis
2. Reusing cached results
3. Detecting changed job descriptions
4. Separating different AI models
5. Rejecting failed analysis
6. Avoiding repeated AI calls

No real AI API calls are made.
"""

from unittest.mock import patch

import pytest

from careerpilot.ai import analysis_cache
from careerpilot.ai.ai_provider import AIProviderManager
from careerpilot.ai.cached_extraction import (
    generate_cached_job_requirements,
)


@pytest.fixture
def isolated_cache(tmp_path, monkeypatch):
    """Use temporary storage instead of the real cache."""

    cache_directory = tmp_path / "ai_cache"

    monkeypatch.setattr(
        analysis_cache,
        "CACHE_DIR",
        cache_directory,
    )

    return cache_directory


def test_save_and_load_analysis(isolated_cache):

    description = "DevOps Engineer requiring AWS"

    analysis = {
        "required_skills": ["AWS"],
        "analysis_status": "success",
    }

    saved = analysis_cache.save_ai_analysis(
        description,
        analysis,
    )

    loaded = analysis_cache.load_ai_analysis(
        description
    )

    assert saved["saved"] is True
    assert loaded["status"] == "hit"
    assert loaded["analysis"] == analysis


def test_changed_description_creates_cache_miss(
    isolated_cache,
):

    analysis_cache.save_ai_analysis(
        "DevOps Engineer requiring AWS",
        {"required_skills": ["AWS"]},
    )

    result = analysis_cache.load_ai_analysis(
        "DevOps Engineer requiring Azure"
    )

    assert result["status"] == "miss"


def test_different_models_have_separate_cache(
    isolated_cache,
):

    description = "Cloud Engineer requiring Terraform"

    analysis_cache.save_ai_analysis(
        description,
        {"required_skills": ["Terraform"]},
        model="ollama:qwen2.5:3b",
    )

    result = analysis_cache.load_ai_analysis(
        description,
        model="gemini:gemini-test-model",
    )

    assert result["status"] == "miss"


def test_failed_analysis_not_cached(
    isolated_cache,
):

    with pytest.raises(ValueError):

        analysis_cache.save_ai_analysis(
            "Test description",
            {
                "analysis_status": "failed",
                "error": "Model unavailable",
            },
        )

    result = analysis_cache.load_ai_analysis(
        "Test description"
    )

    assert result["status"] == "miss"


def test_cached_extraction_avoids_second_ai_call(
    isolated_cache,
):

    prompt = "CareerPilot unique cache test AWS Terraform"

    mock_response = {
        "provider": "ollama",
        "model": "qwen2.5:3b",
        "result": {
            "required_skills": ["AWS", "Terraform"],
        },
    }

    with patch.object(
        AIProviderManager,
        "generate_json_with_metadata",
        return_value=mock_response,
    ) as mock_generate:

        with patch.object(
            AIProviderManager,
            "providers",
            create=True,
        ):
            first = generate_cached_job_requirements(
                prompt
            )

            second = generate_cached_job_requirements(
                prompt
            )

    assert first == second
    assert first["required_skills"] == [
        "AWS",
        "Terraform",
    ]

    assert mock_generate.call_count == 1