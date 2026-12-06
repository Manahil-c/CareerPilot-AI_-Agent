import pytest

from careerpilot.services.profile_service import load_candidate_profile
from careerpilot.schemas.job import JobRecord
from careerpilot.scoring.engine import calculate_technical_match


@pytest.fixture
def candidate():
    """Load the CareerPilot candidate profile."""
    return load_candidate_profile()


def test_alternative_skill_matching(candidate):
    """
    Docker OR Kubernetes should count as one requirement.
    """

    job = JobRecord(
        title="DevOps Engineer",
        description="Requires Linux and Docker or Kubernetes.",
        required_skills=["Linux"],
        alternative_skill_groups=[
            ["Docker", "Kubernetes"]
        ],
        preferred_skills=["Terraform"],
    )

    result = calculate_technical_match(candidate, job)

    assert result["technical_score"] == 87.5

    assert result["total_required_requirements"] == 2

    assert result["matched_skills"] == ["Linux"]

    alternative = result["alternative_skill_matches"][0]

    assert alternative["best_matching_skill"] == "Docker"
    assert alternative["level"] == "working"
    assert alternative["coverage"] == 0.75
    assert alternative["satisfied"] is True


def test_preferred_skill_matching(candidate):
    """Preferred skills should not affect required-skill coverage."""

    job = JobRecord(
        title="Cloud Engineer",
        description="Requires AWS. Terraform is preferred.",
        required_skills=["AWS"],
        preferred_skills=["Terraform"],
    )

    result = calculate_technical_match(candidate, job)

    assert result["technical_score"] == 100.0

    preferred = result["preferred_skill_matches"][0]

    assert preferred["skill"] == "Terraform"
    assert preferred["level"] == "strong"
    assert preferred["matched"] is True


def test_missing_required_skill(candidate):
    """Missing required skills should reduce coverage."""

    job = JobRecord(
        title="Platform Engineer",
        description="Requires Go.",
        required_skills=["Go"],
    )

    result = calculate_technical_match(candidate, job)

    assert result["technical_score"] == 0.0
    assert "Go" in result["missing_skills"]


def test_missing_alternative_group(candidate):
    """An alternative group with no matches contributes zero."""

    job = JobRecord(
        title="Software Engineer",
        description="Requires Go or Rust.",
        alternative_skill_groups=[
            ["Go", "Rust"]
        ],
    )

    result = calculate_technical_match(candidate, job)

    assert result["technical_score"] == 0.0

    alternative = result["alternative_skill_matches"][0]

    assert alternative["best_matching_skill"] is None
    assert alternative["satisfied"] is False


def test_no_required_skills(candidate):
    """No required skills should produce an unknown score."""

    job = JobRecord(
        title="Cloud Engineer",
        description="No technical requirements specified.",
    )

    result = calculate_technical_match(candidate, job)

    assert result["technical_score"] is None
    assert result["total_required_requirements"] == 0


def test_developing_skill(candidate):
    """Developing skills should receive partial coverage."""

    job = JobRecord(
        title="Kubernetes Engineer",
        description="Requires Kubernetes.",
        required_skills=["Kubernetes"],
    )

    result = calculate_technical_match(candidate, job)

    assert result["technical_score"] == 35.0

    assert {
        "skill": "Kubernetes",
        "level": "developing",
    } in result["partial_skills"]


def test_case_insensitive_matching(candidate):
    """Skill matching should ignore capitalization."""

    job = JobRecord(
        title="AWS Engineer",
        description="Requires aws and LINUX.",
        required_skills=["aws", "LINUX"],
    )

    result = calculate_technical_match(candidate, job)

    assert result["technical_score"] == 100.0
    assert result["total_required_requirements"] == 2