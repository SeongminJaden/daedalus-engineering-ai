import json
import numpy as np
import pytest
from core.assembly import forward_kinematics
from core.assembly.statics import gravity_vector, joint_torques
from projects.manipulator import embodiment_lateral_rotor_commission as commission
from projects.manipulator import embodiment_bayonet_contact_joint_drift as study


def test_reproduce_without_simulating(monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("Reconstruction reintegrated the controller")
    monkeypatch.setattr(study.touch.governor,"simulate",forbidden)
    assert (json.dumps(study.audit(),sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()==study.ARCHIVE.read_bytes()


def test_velocity_and_position_continuity_and_force_scores():
    d=json.loads(study.ARCHIVE.read_bytes())
    previous=study.touch.source.radial.previous.pinned(study.touch.ARCHIVE,study.SHA)["case"]
    direction=np.asarray(d["joint_direction_rad_per_m"])
    residual=np.asarray(d["carried_null_velocity_rad_s"])
    row=np.asarray(previous["contact"]["normal_jacobian"])
    assert row@direction==pytest.approx(1.)
    assert row@residual==pytest.approx(0.,abs=1e-16)
    assert residual+direction*previous["contact"]["initial_normal_speed_m_s"]==pytest.approx(previous["state"]["qd_rad_s"])
    for n,c in d["cases"].items():
        assert c["rows"][0]["q_rad"]==previous["state"]["q_rad"]
        assert c["rows"][-1]["recomputed_torques_nm"] is None
        assert c["geometric_raw_force_screen"]==(n=="nominal")
        assert c["geometric_limited_force_screen"]
        assert c["all_within_joint_limits"]


def test_independent_peak_torque_witness_and_exceedance_count():
    d=json.loads(study.ARCHIVE.read_bytes())
    previous=study.touch.source.radial.previous.pinned(study.touch.ARCHIVE,study.SHA)["case"]
    c=d["cases"]["overload"]
    witness=c["rows"][c["peak_tick"]]
    q=np.array(witness["q_rad"])
    donor=study.touch.source.radial.bc._changed_forearm_length(study.touch.source.radial.bc.build_arm(),-.02)
    arm=study.touch.source.transfer.wall.section_arm(donor,(40,80,3.5))
    y=lambda r: forward_kinematics(arm,r).tool_position()[1]
    slope=np.array([(y(q+v)-y(q-v))/2e-6 for v in np.eye(6)*1e-6])
    u=previous["conditions"]["overload"]["run"]["samples"][witness["tick"]]["command_n"]
    tau=joint_torques(arm,q,2700.,.125*gravity_vector())+slope*u
    assert max(abs(tau))==pytest.approx(c["peak_absolute_torque_nm"],abs=1e-8)
    assert sum(max(map(abs,r["recomputed_torques_nm"]))>3.5 for r in c["rows"][:-1])==c["over_cap_ticks"]==37
    assert d["cases"]["nominal"]["over_cap_ticks"]==0
