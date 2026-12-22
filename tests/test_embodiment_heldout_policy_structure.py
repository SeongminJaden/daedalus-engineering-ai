import json
import numpy as np
import pytest
from core.assembly import forward_kinematics,gravity_vector
from projects.manipulator import embodiment_heldout_policy_structure as study


def archive():
    return json.loads((study.retarget.bc.ROOT/"embodiment-heldout-policy-structure-v1.json").read_text())


def test_one_case_by_direct_rectangle_and_integrated_curvature():
    case=archive()["cases"][0]
    row=next(r for r in case["rows"] if r["accepted"])
    base=study.retarget.bc._changed_forearm_length(study.retarget.bc.build_arm(),-.02)
    arm=study.section_arm(base,(50,70,2))
    pose=forward_kinematics(arm,row["q_rad"])
    frame=pose.link_transforms["forearm"]
    root,rotation=frame[:3,3],frame[:3,:3]
    g=rotation.T@gravity_vector()
    w,h,t=.050,.070,.002
    area=w*h-(w-2*t)*(h-2*t)
    iy=(h*w**3-(h-2*t)*(w-2*t)**3)/12
    iz=(w*h**3-(w-2*t)*(h-2*t)**3)/12
    length=case["length_m"]
    uniform=2700.*area*g
    distal=[(.25,pose.tool_position())]
    for name in ("wrist_roll_body","wrist_pitch_body","tool_flange"):
        link=arm.link(name)
        tf=pose.link_transforms[name]
        distal.append((link.mass_kg(2700.),tf[:3,3]+tf[:3,:3]@link.com_local()))
    def moment(x):
        at=np.array([x,0,0])
        return sum((np.cross(rotation.T@(p-root)-at,m*g) for m,p in distal),
                   np.cross([.5*(length-x),0,0],uniform*(length-x)))
    my,mz=moment(0.)[1:]
    axial=(uniform[0]*length+sum(m*g[0] for m,_ in distal))/area
    stress=max(abs(axial-mz*y/iz+my*z/iy) for y in (-h/2,h/2) for z in (-w/2,w/2))
    # Two-point Gauss integrates the cubic tip-displacement integrand exactly.
    dy=dz=0.
    for node in (-1/np.sqrt(3),1/np.sqrt(3)):
        x=length*(node+1)/2
        my,mz=moment(x)[1:]
        weight=length/2*(length-x)/case["modulus_pa"]
        dy+=weight*mz/iz
        dz-=weight*my/iy
    s=row["static_response"]
    assert s["extreme_root_normal_stress_pa"]==pytest.approx(stress,rel=1e-12)
    np.testing.assert_allclose(s["tip_transverse_deflection_local_m"],[0,dy,dz],rtol=1e-12,atol=1e-18)


def test_linked_pose_roster_null_failures_and_witnesses():
    d=study.study()
    assert d==archive()
    parent=study.retarget.frozen.load(*study.SOURCE)
    assert sum(r["static_response"] is not None for c in d["cases"] for r in c["rows"])==42
    assert sum(r["static_response"] is None for c in d["cases"] for r in c["rows"])==30
    for c in d["cases"]:
        src,=[s for s in parent["cases"] if s["design_sha256"]==c["source_design_sha256"]]
        for r in c["rows"]:
            p=src["policies"][r["policy"]]["samples"][r["sample"]]
            assert r["q_rad"]==p["ik"]["retarget_q_rad"]
            assert r["parent_row_sha256"]==study.retarget.bc._digest(p)
            assert (r["static_response"] is not None)==p["ik"]["success"]
