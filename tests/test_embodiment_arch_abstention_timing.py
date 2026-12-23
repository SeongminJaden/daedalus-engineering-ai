import json
from pathlib import Path

import pytest

from projects.manipulator import embodiment_arch_abstention_timing as study


def test_exact_archive_and_refusal_roster():
    report = study.study()
    archive = Path(__file__).resolve().parents[1] / "docs/physical_ai/embodiment-arch-abstention-timing-v1.json"
    assert archive.read_bytes() == (json.dumps(report,sort_keys=True,indent=2)+"\n").encode()
    for arm in report["cases"]:
        candidates = [r for r in arm["rows"] if r["status"] == "kinematic_candidate"]
        assert len(candidates) == 7 and all(r["source_response_sha256"] is None for r in candidates)
        assert all(r["endpoint_nonadjacent_clear"] is False for r in candidates)
        assert sum(r["status"]=="issued_no_fallback" for r in arm["rows"]) == 2
        far, = [r for r in arm["rows"] if r["role"] == "negative_control"]
        assert far["source_position_status"] == "outside_reach_bound" and far["duration_s"] is None


def test_limiting_acceleration_and_shorter_duration():
    d = study.study()
    u = (3-3**.5)/6
    for arm in d["cases"]:
        for r in arm["rows"]:
            if r["duration_s"] is None:
                continue
            span = max(r["joint_travel_rad"])
            acc = 60*u*(1-u)*(1-2*u)*span/r["duration_s"]**2
            assert acc == pytest.approx(d["acceleration_cap_rad_s2"])
            assert acc/.99**2 > d["acceleration_cap_rad_s2"]
            assert 30*(.5**4)*span/r["duration_s"] <= d["speed_cap_rad_s"]
    for r in d["paired"]:
        if r["common_minimum_s"] is not None:
            assert r["nominal_minus_short_s"] < 0


def test_reject_changed_seed(monkeypatch):
    api = study.gate.source.fixed
    load = api.load
    def changed(name,sha):
        data = load(name,sha)
        if name == study.mapping.SOURCE[0]:
            for c in data["cases"]:
                if c["seed_rad"]:
                    c["seed_rad"][0] += .01
        return data
    monkeypatch.setattr(api,"load",changed)
    with pytest.raises(ValueError,match="seed"):
        study.study()
