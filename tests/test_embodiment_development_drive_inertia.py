import json
from pathlib import Path

import pytest

from projects.manipulator import embodiment_development_drive_inertia as study


def test_signed_cancellation_and_timing():
    case = study.fixed_motion([3., 3.], [0., -.005, 0.], 1.)
    assert case["peak_nm"] == 5
    assert case["rms_nm"] == pytest.approx(13**.5)
    assert case["signed_increment_nm"] == 2
    assert case["peak_tick"] == 1
    with pytest.raises(ValueError):
        study.fixed_motion([3.], [0., 0.], -1.)


def test_archive_and_fixed_motion_envelopes():
    archive = Path(__file__).resolve().parents[1] / "docs/physical_ai/embodiment-development-drive-inertia-v1.json"
    result = study.study()
    assert result == json.loads(archive.read_text())
    assert [c["wall_mm"] for c in result["cases"]] == [2, 3, 4]
    for case in result["cases"]:
        assert all(j["minimum"]["intervals_above_10nm"] == 0 for j in case["joints"])
        elbow = case["joints"][2]["maximum"]
        assert elbow["output_referred_inertia_kg_m2"] == pytest.approx((.00012 + .000005)*160**2)
        assert 31 < elbow["peak_nm"] < 32
        assert elbow["intervals_above_10nm"] > 0
