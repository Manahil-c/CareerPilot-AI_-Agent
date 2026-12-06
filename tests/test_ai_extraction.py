import pytest

from careerpilot.ai.job_analyzer import (
    extract_years,
    detect_experience_requirement,
    normalize_skill,
    clean_list,
    skill_has_evidence,
)


@pytest.mark.parametrize(
    "description, expected",
    [
        ("Minimum 3 years experience", 3.0),
        ("At least 5 years experience", 5.0),
        ("7+ years professional experience", 7.0),
        ("Experience not specified", None),
    ],
)
def test_extract_years(description, expected):
    assert extract_years(description) == expected


@pytest.mark.parametrize(
    "description, expected",
    [
        ("Minimum 3 years professional experience", 3.0),
        ("At least 5 years experience", 5.0),
        ("Requires 4 years experience", 4.0),
        ("Experience not specified", None),
    ],
)
def test_experience_fallback(description, expected):

    detected = detect_experience_requirement(description)

    if expected is None:
        assert detected == "unknown"
    else:
        assert extract_years(detected) == expected


@pytest.mark.parametrize(
    "skill, expected",
    [
        ("Amazon Web Services", "aws"),
        ("K8s", "kubernetes"),
        ("CI/CD Pipelines", "ci/cd"),
        ("Microsoft Azure", "azure"),
        ("Terraform", "terraform"),
    ],
)
def test_skill_normalization(skill, expected):
    assert normalize_skill(skill) == expected


def test_duplicate_skill_removal():

    skills = [
        "AWS",
        "Amazon Web Services",
        "Terraform",
        "terraform",
        "Python",
    ]

    result = clean_list(skills)

    assert result == [
        "AWS",
        "Terraform",
        "Python",
    ]


def test_skill_evidence_found():

    description = (
        "We require AWS, Terraform, "
        "Python and Kubernetes experience."
    )

    assert skill_has_evidence("AWS", description) is True
    assert skill_has_evidence("Terraform", description) is True
    assert skill_has_evidence("Kubernetes", description) is True


def test_skill_evidence_missing():

    description = "We require AWS and Linux."

    assert skill_has_evidence("Kubernetes", description) is False