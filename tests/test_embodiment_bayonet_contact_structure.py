import json

import numpy as np
import pytest
from core.assembly import forward_kinematics
from projects.manipulator import embodiment_lateral_rotor_replay as rotor
from projects.manipulator import embodiment_bayonet_contact_structure as study


def test_reproducible_without_rollout(monkeypatch):
    def forbidden(*args,**kwargs):
        pytest.fail("Structural analysis invoked integration")
    monkeypatch.setattr(rotor.loaded.replay.SCHEDULE.servo,"midpoint_step",forbidden)
    assert (json.dumps(study.audit(),sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()==study.ARCHIVE.read_bytes()


def test_complete_phase_sides_and_sampled_gates():
    d=json.loads(study.ARCHIVE.read_bytes())
    assert [(r["tick"],r["side"],r["command_tick"]) for r in d["rows"]]==[
        (tick,side,ct) for tick in range(301) for side,ct in (("incoming",tick-1),("outgoing",tick)) if 0<=ct<300]
    assert all(r["elbow_projection_error_nm"]<1e-8 for r in d["rows"])
    assert d["stress_witness"]==max(d["rows"],key=lambda r:r["stress_pa"])
    assert d["deflection_witness"]==max(d["rows"],key=lambda r:r["tip_displacement_m"])
    assert d["stress_pass"]==(d["stress_witness"]["stress_pa"]<=d["limits"]["stress_limit_pa"])
    assert d["displacement_pass"]==(d["deflection_witness"]["tip_displacement_m"]<=d["limits"]["displacement_limit_m"])
    assert [r["hold_tick"] for r in d["cad"]]==[0,75,150,225,300]
    assert all(len(r["pairs"])==10 for r in d["cad"]) and d["blocked_drives"]


def test_contact_witness_root_moment_and_quadrature():
    d=json.loads(study.ARCHIVE.read_bytes())
    src=study.timestep.source
    parent=src.radial.previous.pinned(study.timestep.ARCHIVE,study.SHA)
    trace=parent["refined"]["trace"]
    r=max((r for r in d["rows"] if r["side"]=="outgoing"),key=lambda r:trace[r["tick"]]["force_n"])
    s=trace[r["tick"]]
    q,v,a=map(np.asarray,(s["q_rad"],s["qd_rad_s"],r["qdd_rad_s2"]))
    arm=src.transfer.wall.section_arm(src.radial.bc._changed_forearm_length(src.radial.bc.build_arm(),-.02),(40,80,3.5))
    reaction=np.array([0.,-s["force_n"],0.])
    old=study.loads(arm,q,v,a,.125,[0.,0.,0.])
    fk=forward_kinematics(arm,q)
    root=fk.link_transforms["forearm"]
    extra_world=root[:3,:3]@(np.array(r["root_moment_nm"])-old["total_root_moment_nm"])
    assert extra_world==pytest.approx(np.cross(fk.tool_position()-root[:3,3],reaction),abs=1e-12)
    load,projected=study.contact_load(arm,q,v,a,.125,reaction)
    assert projected==pytest.approx(s["command"]["applied_nm"][2],abs=1e-8)
    beam=[d["section"][k] for k in ("length_m","ei_y_nm2","ei_z_nm2")]
    _,disp=study.tip_response(*beam,load,quadrature=True)
    assert np.linalg.norm(disp)==pytest.approx(r["tip_displacement_m"],abs=1e-15)
