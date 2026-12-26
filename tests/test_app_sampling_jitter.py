import json
from pathlib import Path

import pytest
from scripts import screen_app_sampling_jitter as study


def test_reproducible_phase_scenarios():
    report = study.audit()
    assert report == json.loads(Path("docs/physical_ai/app-sampling-jitter-v1.json").read_text())
    for row in report["rows"]:
        assert 0 <= row["detected"] <= row["trials"]
        assert 0 <= row["gap_flags"] <= row["trials"]
    assert study.trial(100, 0, 0, 0, 1)["detected"]
    assert not study.trial(100, 50, 0, 0, 1)["detected"]


def test_invalid_jitter_rejected():
    with pytest.raises(ValueError):
        study.trial(100, 0, 50, 0, 1)
