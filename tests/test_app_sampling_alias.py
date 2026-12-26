import json
from pathlib import Path

import pytest
from scripts import screen_app_sampling_alias as study


def test_phase_enumeration_and_archive():
    report = study.audit()
    assert report == json.loads(Path("docs/physical_ai/app-sampling-alias-v1.json").read_text())
    for row in report["rows"]:
        assert row["detected"] == min(row["duration_ms"], row["interval_ms"])
    assert study.trial(100, 30, 0) == study.PEAK_MIB
    assert study.trial(100, 30, 50) == study.BASE_MIB


def test_invalid_phase():
    with pytest.raises(ValueError):
        study.trial(100, 30, 100)
    with pytest.raises(ValueError):
        study.trial(0, 30, 0)
