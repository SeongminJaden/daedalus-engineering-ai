import numpy as np
import pytest
from core.assembly import forward_kinematics
from projects.manipulator import embodiment_short_length_transfer as audit


def short():
    design=audit.source.panel.prior
    return design._changed_forearm_length(design.build_arm(),-.02)


def test_length_mass_wrist_and_observation_shift():
    arm=short()
    section=audit.source.static.beam.section(arm)
    seed=audit.transfer.SEED
    tcp=forward_kinematics(arm,seed).tool_position()
    origin=arm.joint("j4_wrist_roll").origin_transform()
    for dx in audit.OFFSETS_M:
        changed=audit.candidate(arm,dx)
        s=audit.source.static.beam.section(changed)
        assert s["length_m"]==pytest.approx(section["length_m"]+dx)
        assert s["mass_kg"]==pytest.approx(section["mass_kg"]*(1+dx/section["length_m"]))
        assert s["section"]==section["section"] and s["ei_y_nm2"]==section["ei_y_nm2"]
        d=changed.joint("j4_wrist_roll").origin_transform()-origin
        expected=np.zeros((4,4));expected[0,3]=dx
        np.testing.assert_allclose(d,expected,atol=1e-15)
        assert np.linalg.norm(forward_kinematics(changed,seed).tool_position()-tcp)==pytest.approx(abs(dx),abs=1e-15)
    assert audit.source.static.beam.section(arm)==section


def test_frozen_gate_uses_actual_fk_and_original_model_identity():
    record=audit.source.study()["rows"][0]
    arm=short()
    model=record["model"]
    old_digest=audit.source.digest(model)
    target=list(audit.transfer.GOALS[0])
    actual=audit.candidate(arm,.0005)
    req=audit.source.gate.adapter.make_request(forward_kinematics(actual,audit.transfer.SEED).tool_position().tolist(),target)
    identity=audit.source.digest(arm.model_dump(mode="json"))
    decision=audit.source.issue(model,req,identity)
    delta=np.subtract(target,req["tool_xyz"])
    if decision["command_m"] is not None:
        np.testing.assert_allclose(decision["command_m"],req["tool_xyz"]+delta@np.asarray(model["weights"]))
    with pytest.raises(ValueError,match="design"):
        audit.source.issue(model,req,audit.source.digest(actual.model_dump(mode="json")))
    assert audit.source.digest(model)==old_digest


def test_unregistered_offset_or_hash_rejected(tmp_path):
    with pytest.raises(ValueError,match="offset"):
        audit.candidate(short(),.001)
    p=tmp_path/"untrusted.json"
    p.write_text("{}")
    with pytest.raises(ValueError,match="source"):
        audit.study(p,p,p)
