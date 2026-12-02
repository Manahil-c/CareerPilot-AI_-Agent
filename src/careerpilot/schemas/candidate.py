from pydantic import BaseModel, Field


class WorkPreferences(BaseModel):
    global_remote: bool = True
    relocation: bool = True
    sponsorship: bool = True

    preferred_currencies: list[str] = [
        "USD",
        "EUR",
        "GBP",
        "CAD",
        "AUD",
    ]


class SkillsProfile(BaseModel):
    strong: list[str]
    working: list[str]
    developing: list[str]


class CandidateProfile(BaseModel):
    name: str
    current_country: str

    target_roles: list[str]

    years_of_experience: float = Field(
        ge=0,
        description="Actual professional experience in years",
    )

    work_preferences: WorkPreferences
    skills: SkillsProfile

    constraints: list[str] = []
