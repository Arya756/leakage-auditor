import pytest
from pydantic import ValidationError

from leakage_auditor.settings import Settings, load_settings


def test_default_settings_load():
    settings = load_settings()
    assert settings.thresholds.minor_points < settings.thresholds.major_points
    assert settings.budget.sweep_levels == [0.25, 0.40, 0.60, 1.00]
    assert len(settings.checks.enabled) == 8


def test_minor_must_be_below_major():
    with pytest.raises(ValidationError):
        Settings.model_validate(
            {"checks": {"enabled": []}, "thresholds": {"major_points": 3, "minor_points": 10}}
        )


def test_seconds_mode_needs_seconds():
    with pytest.raises(ValidationError):
        Settings.model_validate({"checks": {"enabled": []}, "budget": {"mode": "seconds"}})
