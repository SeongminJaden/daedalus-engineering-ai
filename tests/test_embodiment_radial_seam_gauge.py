import json
import hashlib
import math

import pytest
from core.assembly import forward_kinematics
from projects.manipulator import embodiment_radial_seam_gauge as study


@pytest.fixture(scope="module")
def report():
    return study.audit()


def test_published_report_digest():
    raw = study.source.ARCHIVE.with_name("embodiment-radial-seam-gauge-v1.json").read_bytes()
    assert hashlib.sha256(raw).hexdigest() == "8d2ada5ba8786e284ef868ec75576f7194cb1cc6cb81c09a7194608546bcbda3"


def test_predeclared_world_goals_and_training_separation(report):
    assert report["task"]["goals_m"]==[[.460,.180,.020],[.460,.205,.020]]
    assert report["task"]["split"]=="authored_evaluation"
    assert report["training_families"]==["dogleg","terrace"]
    assert report["task_sha256"]==study.source.digest(study.SPEC)
    train=json.loads(study.source.ARCHIVE.with_name("embodiment-behavior-clone-train-v1.json").read_bytes())
    fake=dict(study.SPEC,goals_m=[train["episodes"][0]["samples"][0]["goal_xyz"],study.SPEC["goals_m"][1]])
    with pytest.raises(ValueError,match="conflict"):
        study.verify_task(fake,train,{"train_content_sha256":train["content_sha256"]})


def test_exact_starts_queries_fk_and_abstention(report):
    fit=json.loads(study.source.radial.ARCHIVE.read_bytes())["model"]
    donor=study.source.radial.bc._changed_forearm_length(study.source.radial.bc.build_arm(),-.02)
    for width,c in report["cases"].items():
        arm=study.source.transfer.wall.section_arm(donor,(40,80,float(width)))
        state=c["start"]
        for i,row in enumerate(c["sites"]):
            assert row["deadline_s"]==3.+.5*i
            if state is None:
                assert row["status"]=="blocked" and row["request"] is row["run"] is None
                continue
            xyz=forward_kinematics(arm,state["q_rad"]).tool_position().tolist()
            assert row["request"]["tool_xyz"]==xyz
            assert row["decision"]==study.source.radial.predict(fit,xyz,row["goal_m"])
            if row["run"]:
                run=row["run"]
                assert all(run["start"][k]==state[k] for k in study.transfer.STATE)
                terminal=run["terminal"]
                assert run["metrics"]["error_m"]==pytest.approx(math.dist(forward_kinematics(arm,terminal["q_rad"]).tool_position(),row["goal_m"]),abs=1e-13)
                state=terminal if row["status"]=="passed" else None
            else:
                assert row["status"]=="abstained" and row["decision"]["command_m"] is row["ik"] is None
                state=None
    assert report["cases"]["3.5"]["start"]!=report["cases"]["4.0"]["start"]


def test_first_abstention_blocks_second_query(monkeypatch):
    calls=[]
    def abstain(model,xyz,goal):
        calls.append(goal)
        return dict(status="abstained_outside_radial_support",command_m=None)
    monkeypatch.setattr(study.source.radial,"predict",abstain)
    def forbidden(*args):
        pytest.fail("Unexpected plant replay after abstention")
    monkeypatch.setattr(study.source.settled,"phase",forbidden)
    r=study.audit()
    assert len(calls)==2 and all(g==study.SPEC["goals_m"][0] for g in calls)
    assert all([s["status"] for s in c["sites"]]==["abstained","blocked"] for c in r["cases"].values())
