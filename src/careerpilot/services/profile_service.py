import json
from pathlib import Path

from careerpilot.schemas.candidate import CandidateProfile


BASE_DIR = Path(__file__).resolve().parents[3]

PROFILE_PATH = BASE_DIR / "data" / "candidate_profile.json"


def load_candidate_profile() -> CandidateProfile:

    with open(PROFILE_PATH, "r", encoding="utf-8") as file:
        profile_data = json.load(file)

    profile = CandidateProfile.model_validate(profile_data)

    return profile
