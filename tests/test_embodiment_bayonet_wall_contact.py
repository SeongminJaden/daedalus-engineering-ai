import json
import numpy as np
import pytest
from core.assembly import forward_kinematics
from projects.manipulator import embodiment_lateral_rotor_replay as rotor
from projects.manipulator import embodiment_bayonet_wall_contact as study


def test_byte_reproduction():
    assert (json.dumps(study.audit(),sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()==study.ARCHIVE.read_bytes()


def test_matched_start_own_commands_and_conditional_gate():
    d=json.loads(study.ARCHIVE.read_bytes())
    old=study.source.radial.previous.pinned(study.timegrid.ARCHIVE,study.beam.SHA)["refined"]
    run=d["candidate_run"]
    assert run["trace_sha256"]==study.source.digest(run["trace"])!=old["trace_sha256"]
    for k in ("q_rad","qd_rad_s","force_n","depth_m","normal_speed_m_s"):
        assert run["trace"][0][k]==old["trace"][0][k]
    assert run["trace"][0]["command"]!=old["trace"][0]["command"]
    assert d["revised_full_prefix"] is None and d["blocked_drives"]
    assert not d["decisions"]["3.5"]["adaptive_eligible"]
    assert not d["decisions"]["4.0"]["raw_eligible"]
    assert len(d["candidate_structural_samples"])==600
    assert d["candidate_peak_stress_pa"]==max(r["stress_pa"] for r in d["candidate_structural_samples"])
    assert len(d["candidate_cad"])==5
    assert d["decisions"]["4.0"]["adaptive_eligible"]==(run["adaptive_target_pass"] and all(d["decisions"]["4.0"]["physical"].values()))


def test_new_assembly_midpoint_force_and_torque_witness():
    d=json.loads(study.ARCHIVE.read_bytes())
    tr=d["candidate_run"]["trace"];s=tr[0]
    q,v,motor=map(np.asarray,(s["q_rad"],s["qd_rad_s"],s["command"]["applied_nm"]))
    arm=study.source.transfer.wall.section_arm(study.source.radial.bc._changed_forearm_length(study.source.radial.bc.build_arm(),-.02),(40,80,4.))
    solve=rotor.plant(1,d["candidate_model"]["inertia_kg_m2"])
    def acceleration(q,v):
        y=lambda x:forward_kinematics(arm,x).tool_position()[1]
        grad=np.array([(y(q+e)-y(q-e))/2e-6 for e in np.eye(6)*1e-6])
        return solve(arm,q,v,motor-grad*1600*max(y(q)-.183,0.),2700.)
    for _ in range(2):
        vm=v+.00025*acceleration(q,v)
        am=acceleration(q+.00025*v,vm)
        q,v=q+.0005*vm,v+.0005*am
    np.testing.assert_allclose(q,tr[1]["q_rad"],rtol=0,atol=1e-11)
    np.testing.assert_allclose(v,tr[1]["qd_rad_s"],rtol=0,atol=1e-10)
