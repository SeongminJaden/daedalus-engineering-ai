from pathlib import Path
import json
import math
import numpy as np

from core.assembly import forward_kinematics, gravity_vector, joint_torques, position_jacobian
from projects.manipulator import embodiment_behavior_clone_detour_local as model


def archive():
    path=Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-behavior-clone-detour-local-v1.json"
    return json.loads(path.read_text())


def test_local_certificates_and_scope():
    j=model.study()
    assert j==archive()
    for r in j["cases"]:
        assert r["prior_global_margin_nm"]<r["certified_margin_nm"]<0
        assert r["status"]=="unresolved" and 0<r["sufficient_radius_deg"]<r["budget_deg"]
        assert abs(np.array(r["projection_weights"])).sum()<=1+1e-12
        assert r["optimized_margin_nm"]<=r["certified_margin_nm"]+1e-12


def test_whole_envelope_at_sufficient_radius_and_nonlinear_vertices():
    box=model.parent.detour.previous.box
    env=box.shared.uncertainty.angles.PAIR.envelope
    previous=env.fb.dynamics.load(*model.SOURCE)
    original=env.access.loaded.model.source.matched.inputs()[-2]
    arms=[env.access.tare.beam.section_arm(original,(50,70,w)) for w in (2,3)]
    rho=env.access.loaded.model.source.DENSITY
    remainder=sum(box.derivative_bounds(a,rho,["j2_shoulder","j3_elbow"],.3,.1) for a in arms)*3
    results=archive()["cases"]
    for c in previous["cases"]:
        if c["offset_deg"]!=5:
            continue
        q=np.array(c["q_rad"])
        tables=[model.prepare(a,rho,q) for a in arms]
        for r in (v for v in results if v["trajectory"]==c["trajectory"]):
            fixed=r["mode"]=="fixed"
            rad=math.radians(r["sufficient_radius_deg"])
            margins=[]
            for weights in (r["projection_weights"],np.array(c["exact"]["projection_weights"]).reshape(4,2)):
                w=np.array(weights);w/=max(1.,np.sum(abs(w)))
                values=[]
                for sign,(tau,grad) in zip((1,-1),tables):
                    g=np.einsum("vpaj,pa->vpj",grad,w)
                    norm=abs(g.sum(axis=1)).sum(axis=1) if fixed else abs(g).sum(axis=(1,2))
                    values.append(min(sign*np.einsum("vpa,pa->v",tau,w)-rad*norm))
                margins.append(sum(values)-np.sum(abs(w)*remainder)*rad**2-.002-1e-10)
            assert max(margins)>0
            for a,check in zip(arms,r["nonlinear_checks"]):
                offsets=np.array(check["replayed_bias_rad"])
                if fixed:
                    assert np.all(offsets==offsets[0])
                assert np.max(abs(offsets))<=math.radians(r["budget_deg"])+1e-12
                for pose in q+offsets:
                    assert a.within_limits(pose,tol=0.)
                    fk=forward_kinematics(a,pose)
                    load=model.VERTICES.index((check["mass_kg"],tuple(check["center_tool_m"])))
                    jac=position_jacobian(a,pose,point_world=fk.tool_position()+fk.tool[:3,:3]@check["center_tool_m"])
                    torque=joint_torques(a,pose,rho)-jac.T@(check["mass_kg"]*gravity_vector())
                    np.testing.assert_allclose(model.at_pose(a,rho,pose)[load],torque[1:3],rtol=0,atol=1e-12)
                assert check["projected_taylor_error_nm"]<=check["remainder_allowance_nm"]+1e-12
