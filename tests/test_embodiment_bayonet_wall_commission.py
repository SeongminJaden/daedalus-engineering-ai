import json
import numpy as np
import pytest
from projects.manipulator import embodiment_lateral_rotor_commission as commission
from projects.manipulator import embodiment_bayonet_wall_commission as study


def test_exact_regeneration_without_successor_execution(monkeypatch):
    def forbidden(*args,**kwargs):
        pytest.fail("Unreleased arm executed a successor")
    monkeypatch.setattr(study.contact.timegrid,"replay",forbidden)
    assert (json.dumps(study.audit(),sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()==study.ARCHIVE.read_bytes()


def test_cap_change_and_commissioning_gates():
    d=json.loads(study.ARCHIVE.read_bytes())
    registry=study.source.radial.previous.pinned(study.contact.demand.registry.ARCHIVE,study.contact.demand.REGISTRY_SHA)
    baseline=registry["candidate"]["movement"]
    run=d["movement"]
    change=d["first_change"]
    assert run["source_reference_sha256"]==baseline["source_reference_sha256"]
    assert run["trace"][:change["tick"]]==baseline["trace"][:change["tick"]]
    count=0
    for row in run["trace"][:-1]:
        c=row["command"]
        np.testing.assert_array_equal(c["applied_nm"],np.clip(c["requested_nm"],-3.5,3.5))
        count+=bool(c["clipped_joints"])
    assert count==run["clipped_commands"]>0
    assert "unclipped" in d["failed_movement_gates"]
    assert d["contact"]["result"] is d["placement_release"] is d["hold"]["result"] is None
    assert all(m["result"] is None for m in d["marks"])
    assert d["prior_matched_state_result"]["adaptive_eligible"] and not d["full_prefix_pass"]


def test_changed_load_joint_acceleration_witness():
    d=json.loads(study.ARCHIVE.read_bytes())
    s=d["movement"]["trace"][d["first_change"]["tick"]]
    donor=study.source.radial.bc._changed_forearm_length(study.source.radial.bc.build_arm(),-.02)
    arm=study.source.transfer.wall.section_arm(donor,(40,80,4.))
    solve=commission.transfer.prior.plant(1,d["identity"]["inertia_kg_m2"])
    q,v=map(np.asarray,(s["q_rad"],s["qd_rad_s"]))
    tau=np.asarray(s["command"]["applied_nm"]);dt=1/256
    for _ in range(8):
        vm=v+dt*.5*solve(arm,q,v,tau,2700.)
        am=solve(arm,q+.5*dt*v,vm,tau,2700.)
        q,v=q+dt*vm,v+dt*am
    next_row=d["movement"]["trace"][s["tick"]+1]
    np.testing.assert_allclose(q,next_row["q_rad"],rtol=0,atol=1e-14)
    np.testing.assert_allclose(v,next_row["qd_rad_s"],rtol=0,atol=1e-14)
