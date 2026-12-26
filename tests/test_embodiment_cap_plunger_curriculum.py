import math
import pytest


@pytest.fixture(scope="module")
def study():
    from projects.manipulator import embodiment_cap_plunger_curriculum
    return embodiment_cap_plunger_curriculum


def test_fitting_reads_only_parent_and_reproduces_distinct_labels(study,monkeypatch):
    pinned = study.io.pinned
    def training_only(ref):
        assert ref == study.cap.indicator.MODEL
        return pinned(ref)
    monkeypatch.setattr(study.io,"pinned",training_only)
    rows, model = study.train()
    assert len({tuple(r["label_m"]) for r in rows}) == 18
    assert model["body"]["training_sha256"] == study.io.digest(rows)
    abstain = dict(status="abstained",command_m=None)
    for r in rows:
        action = study.decide(model,abstain,r["tool_m"],r["goal_m"])
        assert action["branch"] == "axis_face_shell_linear"
        assert [a-b for a,b in zip(action["command_m"],r["tool_m"])] == pytest.approx(r["label_m"])
    with pytest.raises(ValueError,match="Invalid model"):
        study.decide(dict(model,sha256="invalid"),abstain,rows[0]["tool_m"],rows[0]["goal_m"])


def test_reused_query_and_no_fabricated_physical_evidence(study,monkeypatch):
    def forbidden(*args,**kwargs):
        pytest.fail("abstained query triggered downstream evaluation")
    monkeypatch.setattr(study.sim.source.radial.bc,"solve_position",forbidden)
    monkeypatch.setattr(study.cap.loaded,"movement",forbidden)
    report = study.audit()
    assert report["status"] == report["baseline"]["status"] == "abstained"
    assert report["gaps"]["delta_m"] > .004 and report["gaps"]["goal_m"] > .004
    assert math.dist(report["tool_m"],report["goal_m"]) > report["model"]["body"]["radius_m"]
    assert report["action"]["command_m"] is None
    assert all(report[k] is None for k in ("ik","forecast","run"))
    assert report["assessment"]["passed"] is None and report["assessment"]["metrics"] is None
