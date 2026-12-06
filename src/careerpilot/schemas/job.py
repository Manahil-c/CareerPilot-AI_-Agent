"""
CareerPilot AI - Job Data Schema

Stores structured job information and separates
technical requirements from items needing review.
"""

from pydantic import BaseModel, Field


class JobRecord(BaseModel):

    title: str

    company: str | None = None

    location: str | None = None

    remote_type: str = "unknown"

    sponsorship: str = "unknown"

    alternative_skill_groups: list[list[str]] = Field(
        default_factory=list
    )

    required_skills: list[str] = Field(
        default_factory=list
    )

    preferred_skills: list[str] = Field(
        default_factory=list
    )

    technical_requirements_for_review: list[str] = Field(
        default_factory=list
    )

    years_required: float | None = Field(
        default=None,
        ge=0
    )

    salary_min: float | None = None

    salary_max: float | None = None

    currency: str | None = None

    description: str
