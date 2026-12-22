import json
import pytest
from projects.manipulator import embodiment_development_wall_corners as model


def test_loaded_nominal_replay_and_independent_wall_corners():
    m=model.prior.prior.model
    path=m.DATA/"embodiment-development-wall-corners-v1.json"
    data=json.loads(path.read_text())
    assert data.pop("content_sha256")==m._digest(data)==model.study()["content_sha256"]
    assert len(data["scenarios"])==8
    for group in data["cases"]:
        assert [c["offset_mm"] for c in group]==[-.1,0.,.1]
        assert len({c["design_sha256"] for c in group})==3
        for row in group:
            assert group[1]["design_sha256"]==row["parent_design_sha256"]
            assert [s["step"] for s in row["samples"] if s["effective"] is None]==[0,27]
            t=row["wall_mm"]*.001
            assert row["mass_kg"]==pytest.approx(2700*.14546153846153848*(.05*.07-(.05-2*t)*(.07-2*t)))
    for s in data["scenarios"]:
        assert set(s["frontier_among_three"])==set(s["corner_designs"])
