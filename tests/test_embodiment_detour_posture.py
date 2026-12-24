import hashlib
import json
import numpy as np
import pytest
from core.assembly import forward_kinematics, gravity_vector, joint_torques
from projects.manipulator import embodiment_detour_posture as study

ARCHIVE=study.SOURCE.with_name("embodiment-detour-posture-v1.json")


def test_selection_and_bounded_descent():
    r=json.loads(ARCHIVE.read_bytes())
    assert hashlib.sha256(study.SOURCE.read_bytes()).hexdigest()==r["source_sha256"]==study.SHA
    assert [s["tick"] for s in r["gravity_stress_roster"]]==list(range(149))
    w=max(r["gravity_stress_roster"],key=lambda s:s["stress_pa"])
    assert w["tick"]==r["selected_tick"] and w["q_rad"]==r["original"]["q_rad"]
    assert w["stress_pa"]==r["original"]["stress_pa"]
    arm,*_=study.short.sources()
    prev=r["original"]
    for a in r["trials"]:
        assert a["iteration"]<=8 and a["projection_steps"]<=8 and a["step_rad"] in study.STEPS
        if a["accepted"]:
            nxt=a["witness"]
            assert nxt["clear"] and arm.within_limits(nxt["q_rad"],tol=0.)
            assert nxt["objective"]<prev["objective"] and nxt["error_m"]<=study.POSITION_TOL_M
            prev=nxt
    assert r["final"]==prev


def test_independent_final_stock_and_loaded_beam():
    r=json.loads(ARCHIVE.read_bytes())
    arm,*_=study.short.sources()
    stock=study.short.loaded.replay.ticks.parent.stock
    kernel=stock.geometry.cad.require_kernel()
    beam=study.short.loaded.replay.SCHEDULE.parent.beam.beam
    elbow=next(i for i,j in enumerate(arm.actuated_joints()) if j.child=="forearm")
    for w in (r["original"],r["final"]):
        q=np.array(w["q_rad"])
        np.testing.assert_allclose(forward_kinematics(arm,q).tool_position(),r["target_m"],atol=1e-8,rtol=0.)
        pairs=[p for p in stock.geometry.contacts(arm,q,kernel) if not p["adjacent"]]
        assert len(pairs)==len(w["pairs"])==10
        assert [(p["pair"],p["status"],p["distance_mm"]) for p in pairs]==[
            (p["pair"],p["status"],p["distance_mm"]) for p in w["pairs"]]
        tau=joint_torques(arm,q,2700.,tip_force_n=.125*gravity_vector())
        np.testing.assert_allclose(tau,w["holding_nm"],atol=1e-10)
        z=np.zeros(6)
        load=beam.response(arm,beam.section(arm),(q,z,z),.125,tau,elbow)
        assert load["peak_stress_pa"]==pytest.approx(w["stress_pa"],abs=1e-8)
        assert load["tip_displacement_m"]==pytest.approx(w["displacement_m"],abs=1e-16)
        assert w["objective"]==max(w[k]/r["limits"][k] for k in study.short.gravity.KEYS)


def test_joint_limit_rejection():
    arm,*_=study.short.sources()
    q=np.zeros(6)
    q[1]=1000.
    _,iterations,status=study.project(arm,q,np.ones(3))
    assert (iterations,status)==(0,"joint_limit")


def test_stationary_beam_from_component_weights():
    from core.assembly.statics import link_com_positions
    r=json.loads(ARCHIVE.read_bytes())
    arm,*_=study.short.sources()
    fore=arm.link("forearm")
    props=fore.genome.section_properties()
    section=study.short.loaded.replay.SCHEDULE.parent.beam.beam.section(arm)
    length=fore.length_m
    for w in (r["original"],r["final"]):
        q=w["q_rad"]
        fk=forward_kinematics(arm,q)
        frame=fk.link_transforms["forearm"]
        axes=frame[:3,:3]
        root=frame[:3,3]
        ex=np.array([1.,0.,0.])
        tip=root+length*axes[:,0]
        centers=link_com_positions(arm,q)
        distal=[]
        names=[j.child for j in arm.ordered_joints()]
        for name in names[names.index("forearm")+1:]:
            distal.append((centers[name],arm.link(name).mass_kg(2700.)))
        distal.append((fk.tool_position(),.125))
        force=axes.T@sum((mass*gravity_vector() for _,mass in distal))
        moment=axes.T@sum((np.cross(pos-tip,mass*gravity_vector()) for pos,mass in distal))
        own=axes.T@(fore.mass_kg(2700.)*gravity_vector())
        root_m=moment+length*np.cross(ex,force+.5*own)
        sec=fore.genome.section
        peak=(abs((force+own)[0])/props.area_m2+abs(root_m[2])*sec.outer_height_m/(2*props.i_x_m4)
              +abs(root_m[1])*sec.outer_width_m/(2*props.i_y_m4))
        tip_terms=(moment*length**2/2+np.cross(ex,force)*length**3/3+np.cross(ex,own)*length**3/8)
        tip_norm=np.hypot(tip_terms[2]/section["ei_z_nm2"],tip_terms[1]/section["ei_y_nm2"])
        assert peak==pytest.approx(w["stress_pa"],abs=1e-8)
        assert tip_norm==pytest.approx(w["displacement_m"],abs=1e-16)
