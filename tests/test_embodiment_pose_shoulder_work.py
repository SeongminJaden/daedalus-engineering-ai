import json
from pathlib import Path

import pytest

from projects.manipulator import embodiment_pose_shoulder_work as study


def test_archive_and_paired_work_tradeoff():
    result = study.study()
    archive = Path(__file__).resolve().parents[1] / "docs/physical_ai/embodiment-pose-shoulder-work-v1.json"
    assert archive.read_bytes() == (json.dumps(result, indent=2, sort_keys=True) + "\n").encode()
    assert [c["triple_exceedance_count"] for c in result["cases"]] == [34, 17]
    assert result["four_minus_three_point_five_j"]["positive_work_j"] == pytest.approx(.00100116557)
    assert result["four_minus_three_point_five_j"]["absorbed_work_j"] == pytest.approx(.001176843566)
    for c in result["cases"]:
        fine = c["grids"]["129"]["totals"]
        assert fine["net_work_j"] == pytest.approx(fine["positive_work_j"] - fine["absorbed_work_j"])
        assert max(abs(fine[k]-c["grids"]["65"]["totals"][k]) for k in fine) < 3e-9


def test_signed_power_and_irregular_clock():
    rows = [dict(interval=0, time_s=t, shoulder_torque_nm=x, shoulder_speed_rad_s=-2.)
            for t, x in [(0, -2), (1, 0), (3, 3)]]
    assert study.integrate(rows) == dict(positive_work_j=2., absorbed_work_j=6., net_work_j=-4.)
    with pytest.raises(ValueError):
        study.integrate([rows[1], rows[0]])
    with pytest.raises(ValueError):
        study.integrate([rows[0], dict(rows[1], interval=1)])


def test_refuses_modified_trace(monkeypatch):
    api = study.refined.wall.payload
    orig = api.load

    def bad(name, sha):
        data = orig(name, sha)
        data["cases"][0]["samples"][0]["shoulder_speed_rad_s"] += 1
        return data

    monkeypatch.setattr(api, "load", bad)
    with pytest.raises(ValueError, match="source trace"):
        study.study()
