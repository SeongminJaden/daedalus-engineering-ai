import json
from pathlib import Path

import pytest

from projects.manipulator import embodiment_pose_coexceedance as study


def test_archive_and_paired_counts():
    report = study.screen(3.25, 110000., 3.5e-7)
    archived = Path(__file__).resolve().parents[1] / "docs/physical_ai/embodiment-pose-coexceedance-v1.json"
    assert archived.read_bytes() == (json.dumps(report, indent=2, sort_keys=True) + "\n").encode()
    assert report["unassessed_payloads_kg"] == [0., .25]
    all_three = "+".join(study.FIELDS)
    assert [c["exceedances"][all_three]["count"] for c in report["cases"]] == [0, 0, 0, 0, 17, 9]
    assert [r["counts"][all_three]["short_minus_nominal"] for r in report["pairs"]] == [0, -17, -9]
    assert all(c["sample_count"] == 195 for c in report["cases"])
    src = study.parent.nominal.mid.wall.payload.load(study.MID, study.MID_SHA)
    for c in report["cases"]:
        record, = [r for r in src["cases"] if r["design_sha256"] == c["design_sha256"]]
        hits = [[r["interval"], r["grid_index"]] for r in record["samples"]
                if abs(r["shoulder_torque_nm"]) > 3.25 and r["peak_stress_pa"] > 110000 and r["tip_displacement_m"] > 3.5e-7]
        assert hits == c["exceedances"][all_three]["indices"]


def test_equality_and_missing_limits():
    row = dict(interval=0, grid_index=1, shoulder_torque_nm=-2., peak_stress_pa=2., tip_displacement_m=1.)
    checks = study.summarize([row], dict(zip(study.FIELDS, (2., 1., None))))
    assert checks["shoulder_torque_nm"]["count"] == 0
    assert checks["peak_stress_pa"]["indices"] == [[0, 1]]
    assert checks["peak_stress_pa+tip_displacement_m"] is None
    with pytest.raises(ValueError):
        study.screen(float("nan"))


def test_rejects_modified_sample(monkeypatch):
    api = study.parent.nominal.mid.wall.payload
    original = api.load

    def changed(name, sha):
        data = original(name, sha)
        if name == study.MID:
            data["cases"][0]["samples"][0]["time_s"] += 0.1
        return data

    monkeypatch.setattr(api, "load", changed)
    with pytest.raises(ValueError, match="Mismatched"):
        study.screen()
