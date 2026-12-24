import hashlib
import json
import numpy as np
import pytest
from core.assembly import forward_kinematics, gravity_vector, joint_torques
from core.assembly.statics import link_com_positions
from projects.manipulator import embodiment_nominal_loaded_posture as study


def test_infeasible_selection_and_projection():
    r=json.loads(study.ARCHIVE.read_bytes())
    raw=study.SOURCE.read_bytes()
    assert hashlib.sha256(raw).hexdigest()==r["gravity_source_sha256"]
    src=json.loads(raw)
    ranking=[(max(row["loaded"][k]/limit for k,limit in r["limits"].items()),row["tick"]) for row in src["rows"]]
    assert len(ranking)==149 and r["selected"]["tick"]==max(ranking)[1]
    assert r["original"]["objective"]==max(ranking)[0]>1.
    arm=study.gravity.loaded.assembly()
    prev=r["original"]
    for trial in r["trials"]:
        assert trial["iteration"]<=8 and trial["projection_steps"]<=8
        if trial["accepted"]:
            cur=trial["witness"]
            assert cur["objective"]<prev["objective"] and cur["clear"] and arm.within_limits(cur["q_rad"],tol=0.)
            assert np.linalg.norm(forward_kinematics(arm,cur["q_rad"]).tool_position()-r["goal_m"])<=1e-8
            prev=cur
    assert r["final"]==prev
    assert r["passes_static_screen"]==bool(prev["clear"] and max(prev["ratios"].values())<=1.)


def test_independent_stock_torque_and_stationary_beam():
    r=json.loads(study.ARCHIVE.read_bytes())
    arm=study.gravity.loaded.assembly()
    link=arm.link("forearm")
    L=link.length_m
    props=link.genome.section_properties()
    geom=link.genome.section
    beam=study.gravity.loaded.replay.SCHEDULE.parent.beam.beam.section(arm)
    stock=study.gravity.loaded.replay.ticks.parent.stock
    kernel=stock.geometry.cad.require_kernel()
    for w in (r["original"],r["final"]):
        q=w["q_rad"]
        fk=forward_kinematics(arm,q)
        g=gravity_vector()
        np.testing.assert_allclose(joint_torques(arm,q,2700.,tip_force_n=.125*g),w["holding_nm"],atol=1e-10)
        pairs=[p for p in stock.geometry.contacts(arm,q,kernel) if not p["adjacent"]]
        assert [(p["pair"],p["status"],p["distance_mm"]) for p in pairs]==[
            (p["pair"],p["status"],p["distance_mm"]) for p in w["pairs"]]
        frame=fk.link_transforms["forearm"]
        R=frame[:3,:3]
        ex=np.eye(3)[0]
        tip=frame[:3,3]+L*R[:,0]
        names=[j.child for j in arm.ordered_joints()]
        centers=link_com_positions(arm,q)
        distal=[(centers[n],arm.link(n).mass_kg(2700.)) for n in names[names.index("forearm")+1:]]
        distal.append((fk.tool_position(),.125))
        force=R.T@sum(m*g for _,m in distal)
        moment=R.T@sum(np.cross(p-tip,m*g) for p,m in distal)
        own=R.T@(link.mass_kg(2700.)*g)
        root_m=moment+L*np.cross(ex,force+.5*own)
        stress=(abs((force+own)[0])/props.area_m2+abs(root_m[2])*geom.outer_height_m/(2*props.i_x_m4)
                +abs(root_m[1])*geom.outer_width_m/(2*props.i_y_m4))
        bending=moment*L**2/2+np.cross(ex,force)*L**3/3+np.cross(ex,own)*L**3/8
        disp=np.hypot(bending[2]/beam["ei_z_nm2"],bending[1]/beam["ei_y_nm2"])
        assert stress==pytest.approx(w["stress_pa"],abs=1e-8)
        assert disp==pytest.approx(w["displacement_m"],abs=1e-16)


def test_archive_regeneration():
    actual=json.dumps(study.audit(),sort_keys=True,indent=2,allow_nan=False)+"\n"
    assert actual==study.ARCHIVE.read_text()
