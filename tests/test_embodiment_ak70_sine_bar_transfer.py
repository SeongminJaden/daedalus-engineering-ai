import math
import pytest
from projects.manipulator import embodiment_ak70_sine_bar_transfer as study


def test_single_target_obeys_inclination_and_vertical_standoff():
    g = study.fixture()
    low, high = g["low_pin_mm"], g["high_pin_mm"]
    assert math.dist(low, high) == pytest.approx(50)
    assert high[2] - low[2] == pytest.approx(25)
    assert g["goal_m"] == pytest.approx([.453301270189, .140, .080])


def test_registered_history_and_no_policy_after_exclusion(monkeypatch):
    p = study.prior
    previous = p.enc.io.pinned(study.BELLOWS)["experiment"]
    guards = p.enc.cube.pan.fixture.prior.s
    registered_admission = guards.admission
    def exclusion(goal, tool, history, training):
        assert goal == study.fixture()["goal_m"]
        assert p.enc.io.digest(history) != previous["plan"]["history_sha256"]
        assert p.enc.io.digest(training) == previous["plan"]["training_sha256"]
        return registered_admission(goal, tool, history, training)
    monkeypatch.setattr(guards, "admission", exclusion)
    monkeypatch.setattr(p.enc.cube.adapter, "predict", lambda *a: pytest.fail("policy reached"))
    r = study.report()
    e = r["experiment"]
    assert e["plan"]["sources"][study.BELLOWS[0]] == study.BELLOWS[1]
    assert e["plan"]["max_runs"] == 1 and e["run"] is None
    assert [c["status"] for c in r["choices"]] == ["excluded", "abstained_on_encoder"]


def test_witness_ties_and_exact_displacement_are_bound_to_banks():
    p = study.prior
    goal, tool = [0.,0.,0.], [.05,0.,0.]
    history = ([[-.02,0.,0.],[.02,0.,0.]],[[-.05,0.,0.]])
    training = [dict(goal_m=[.004,0.,0.], delta_m=[-.10,0.,0.])]
    plan = dict(history_sha256=p.enc.io.digest(history),training_sha256=p.enc.io.digest(training),
                historical_min_m=.020,training_min_m=.004)
    gate = p.enc.cube.pan.fixture.prior.s.admission(goal,tool,history,training)
    evidence = p.admission_witnesses(goal,tool,history,training,plan,gate)
    assert evidence["witnesses"]["historical_goal"]["index"] == 0
    assert evidence["witnesses"]["historical_goal"]["margin_m"] == 0
    assert evidence["rejection_reasons"] == ["historical_delta_overlap"]
    assert evidence["exact_matches"]["historical_delta"]["xyz_m"] == history[1][0]
    with pytest.raises(ValueError, match="digest"):
        p.admission_witnesses(goal,tool,history,training,dict(plan,history_sha256="altered"),gate)
