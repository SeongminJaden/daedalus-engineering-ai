from copy import deepcopy
import numpy as np
import pytest
from projects.manipulator import embodiment_shim_equivariant_sequence as study


def test_gain_support_and_family_validation():
    train=study.demos.load_train()
    m=study.fit(train)
    assert m["body"]["gain"]==1. and m["body"]["enabled"]
    assert set(m["body"]["training_folds"])=={"terrace","dogleg"}
    for radius in m["body"]["support_m"]:
        assert study.infer(m,[0,0,0],[radius,0,0])["status"]=="issued"
    assert study.infer(m,[0,0,0],[0,0,0])["command_m"] is None
    assert study.infer(m,[0,0,0],[1,0,0])["command_m"] is None
    changed=deepcopy(train)
    for ep in changed["episodes"]:
        if ep["task"]["family"]=="dogleg":
            for s in ep["samples"]:
                s["action_m"]=(.8*np.array(s["action_m"])).tolist()
    changed["content_sha256"]=study.demos.dataset.digest({k:v for k,v in changed.items() if k!="content_sha256"})
    denied=study.fit(changed)
    assert not denied["body"]["enabled"]
    assert study.infer(denied,[0,0,0],[.012,0,0])["status"]=="family_validation_failed"


def test_resealed_heldout_family_and_changed_model_rejected():
    train=study.demos.load_train()
    m=study.fit(train)
    train["episodes"][0]["task"].update(family="shim_carrier",split="prospective_transfer")
    train["content_sha256"]=study.demos.dataset.digest({k:v for k,v in train.items() if k!="content_sha256"})
    with pytest.raises(ValueError,match="family or split"):
        study.fit(train)
    m["body"]["gain"]=.9
    with pytest.raises(ValueError,match="integrity"):
        study.infer(m,[0,0,0],[.012,0,0])


def test_closed_loop_and_entry_abstention_control():
    d=study.audit()
    shim=study.old.pinned(study.demos.ARCHIVE.with_name("embodiment-shim-carrier-transfer-v1.json"),study.old.DONOR_SHA)
    assert d["required"]==d["passed"]==2
    assert d["prior_rotated_entry"]=="abstained_outside_training_hull"
    state=shim["release"]
    for leg,control in zip(d["legs"],shim["legs"],strict=True):
        assert leg["start_sha256"]==study.demos.dataset.digest(state)
        assert leg["identical_control_run"] and leg["full_run_sha256"]==study.demos.dataset.digest(control["run"])
        assert leg["reserve_pass"] and leg["clipped_commands"]==0
        last=control["run"]["trace"][-1]
        state={k:last[k] for k in ("q_rad","qd_rad_s","reference_q_rad")}
