from apps.api.main import load_candidate_profile


def test_profile_loads():
    profile = load_candidate_profile()

    assert profile.name == "Minahil Iqbal"
    assert profile.current_country == "Pakistan"
    assert profile.years_of_experience >= 0
    assert len(profile.target_roles) > 0
    assert profile.work_preferences.global_remote is True
