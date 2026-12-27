import math
import pytest
from projects.manipulator import embodiment_frame_diagonal_cube_transfer as study


def test_training_has_no_evaluation_inputs(monkeypatch):
    source=study.io.pinned(study.pan.prior.ADAPTED)
    def forbidden(*args):
        raise AssertionError("Fitting must not load midpoint history or score any goal")
    monkeypatch.setattr(study,"midpoint",forbidden)
    monkeypatch.setattr(study.adapter,"predict",forbidden)
    rows,model=study.train(source)
    assert len({tuple(r["delta_m"]) for r in rows})==8
    assert all(math.isclose(math.dist(r["goal_m"],r["tool_m"]),math.sqrt(3)*.1) for r in rows)
    assert model["body"]["radius_m"]==pytest.approx(math.sqrt(3)*.1)
    assert model["body"]["parent"]==source["model"]["sha256"]


def test_admission_and_paired_support_with_control_preserved():
    d=study.report()
    assert d["midpoint_control"]==["excluded","blocked_predecessor"]
    assert d["admission"]["admitted"] and d["admission"]["training_delta_gap_m"]>=.004
    assert d["admission"]["historical_goal_gap_m"]>=.020
    assert all(r["status"]=="abstained" for r in d["rows"]["signed_axis"].values())
    assert len(d["endpoints"])==1
    assert all(r["status"]=="static_pass" and r["dynamics"] is None for r in d["rows"]["cube"].values())
