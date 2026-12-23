import json
from pathlib import Path

import pytest

from projects.manipulator import embodiment_pose_dynamic_filter as study


def test_reproduce_and_design_roster():
    result = study.screen(150000., 5e-7, 3.9)
    path = Path(__file__).resolve().parents[1] / "docs/physical_ai/embodiment-pose-dynamic-filter-v1.json"
    assert path.read_bytes() == (json.dumps(result, indent=2, sort_keys=True) + "\n").encode()
    assert len(result["cases"]) == 6
    passed = [c for c in result["cases"] if c["status"] == "passes_scenario"]
    assert [(c["change_m"], c["wall_mm"]) for c in passed] == [(-.02, 3.5)]
    assert all([r["payload_kg"] for r in c["loads"]] == [0, .125, .25] for c in result["cases"])


def test_midpoint_torque_replayed_from_archived_samples_and_limits():
    src = study.nominal.mid.wall.payload.load(study.nominal.SOURCE, study.nominal.SHA)
    control = src["cases"][0]
    peak = max(abs(r["shoulder_torque_nm"]) for r in control["samples"])
    for cap, check in [(peak, True), (peak-1e-8, False)]:
        case = next(c for c in study.screen(dynamic_torque_limit_nm=cap)["cases"]
                    if c["design_sha256"] == control["design_sha256"])
        row = case["loads"][1]
        assert row["demands"][study.TORQUE] == peak
        assert row["checks"][study.TORQUE] is check
        assert row["status"] == ("unassessed" if check else "excluded")
    with pytest.raises(ValueError):
        study.screen(dynamic_torque_limit_nm=-1)


def test_rejects_schedule_mismatch(monkeypatch):
    module = study.nominal.mid.wall.payload
    original = module.load

    def bad(name, digest):
        data = original(name, digest)
        if name == study.nominal.SOURCE:
            data["cases"][0]["source_joint_records_sha256"] = "mismatch"
        return data

    monkeypatch.setattr(module, "load", bad)
    with pytest.raises(ValueError, match="Unmatched design"):
        study.screen()
