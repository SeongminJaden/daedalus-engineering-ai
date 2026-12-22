import json
from pathlib import Path

import pytest

from projects.manipulator import embodiment_development_drive_screen as drive


def test_frozen_archive_and_archetype_failures():
    output = drive.study()
    archive = Path(__file__).resolve().parents[1] / "docs/physical_ai/embodiment-development-drive-screen-v1.json"
    assert output == json.loads(archive.read_text())
    for case in output["cases"]:
        joints = case["joints"]
        assert [len(j["scalar_catalog_checks"]["passing"]) for j in joints] == [28, 26, 27, 28, 28, 28]
        assert set(joints[1]["scalar_catalog_checks"]["rejected"]["bldc_50w/planetary_10"]) == {"continuous torque"}


def test_timing_and_signal_alignment():
    states = [dict(index=i, q_rad=[0]*6, v_rad_s=[i/400]*6) for i in range(541)]
    rows = [dict(step=i, q_rad=s["q_rad"], v_rad_s=s["v_rad_s"],
                 command=dict(clipped=False, applied_nm=[2.]*6, requested_nm=[2.]*6))
            for i,s in enumerate(states[::20])]
    rows[0]["command"]["requested_nm"] = rows[0]["command"]["applied_nm"] = [-4.]*6
    rows[-1]["command"] = None
    joint = drive.demands(states, rows)[0]
    assert joint["move_rms_output_torque_nm"] == pytest.approx(((16 + 26*4)/27)**.5)
    assert joint["peak_output_torque_nm"] == 4
    assert joint["peak_speed_rad_s"] == 1.35
    assert joint["peak_interval_mean_acceleration_rad_s2"] == pytest.approx(1)
    rows[1]["q_rad"] = [1]*6
    with pytest.raises(ValueError, match="differ"):
        drive.demands(states, rows)
