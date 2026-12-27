import pytest
from projects.manipulator import embodiment_ak70_encoder_postures as study


def test_reject_borrowed_release_and_changed_command_lineage():
    doc = study.io.pinned(study.SOURCE)
    assert study.handoff(doc) == doc["release"]
    doc["tasks"]["encoder"]["release_sha256"] = "other release"
    with pytest.raises(ValueError, match="release"):
        study.handoff(doc)


def test_endpoint_gate_and_stable_minimum_joint_displacement():
    def row(name,travel,eligible):
        return dict(seed=name, joint_change_rad=travel, status="static_pass" if eligible else "static_failed",
                    endpoint=dict(eligible=eligible, checks={"holding":eligible}))
    assert study.choose([row("closest",.01,False)]) is None
    assert study.choose([row("a",1,True),row("b",.2,True),row("c",.2,True)]) == "b"


def test_exact_registered_roster_and_reproduction():
    out = study.report()
    assert [r["seed"] for r in out["rows"]] == ["carried","wrist_pitch_minus","wrist_pitch_plus","elbow_reflected"]
    assert out["rows"][0]["endpoint"]["checks"]["holding"] is False
    assert out["dynamics"] is None and out["connection"] is None
