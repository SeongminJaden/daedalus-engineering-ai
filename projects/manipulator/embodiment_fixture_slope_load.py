"""Loaded output torques and internal knot jumps on two frozen development interpolants."""
import json

import numpy as np
from scipy.interpolate import CubicHermiteSpline

from core.assembly import geometric_jacobian
from physics.dynamics.equations import inverse_dynamics, mass_matrix
from .embodiment_fixture_load import DEVELOPMENT_IDS, MANIFEST_SHA256, load_spec
from .embodiment_fixture_slopes import FEEDFORWARD_SHA, extrema, task_twist
from .embodiment_fixture_wrench import DENSITY, ROOT, frozen, frozen_arms
from .embodiment_forward import point_terms
from .embodiment_path import waypoints

SLOPES_SHA = "5f4a17b6f99afe868bfd280168c9252691a2673e7143bd5da6956c11638cec16"


def analyze(arm,q,times,slopes,mass,com,limits,n,control):
    spline=CubicHermiteSpline(times,q,slopes)
    torques=[]
    sites=[]
    jumps=[]
    extrema_by_segment=[]
    previous=None
    for i,h in enumerate(np.diff(times)):
        coefficients=spline.c[:,i]
        extrema_by_segment.append([extrema(column,h) for column in coefficients.T])
        a,b,c,d=coefficients
        for j in range(n+1):
            x=h*j/n
            p,v,acc=((a*x+b)*x+c)*x+d,(3*a*x+2*b)*x+c,6*a*x+2*b
            inertia,gravity,bias=point_terms(arm,p,v,mass,com)
            tau=inverse_dynamics(arm,p,v,acc,DENSITY)+inertia@acc+gravity+bias
            torques.append(tau)
            sites.append(dict(segment=i,subdivision=j,time_s=float(times[i]+x)))
            if j==0 and previous is not None:
                p0,v0,a0,tau0=previous
                if not np.allclose(p,p0,atol=1e-13,rtol=0) or not np.allclose(v,v0,atol=1e-13,rtol=0):
                    raise ValueError("Discontinuous position or velocity")
                jump=tau-tau0
                delta=acc-a0
                expected=(mass_matrix(arm,p,DENSITY)+inertia)@delta
                error=float(np.linalg.norm(jump-expected,np.inf))
                if not error<1e-10:
                    raise ValueError("Torque jump differs from loaded inertia times acceleration jump")
                jumps.append(dict(knot=i,time_s=float(times[i]),acceleration_jump_rad_s2=delta.tolist(),
                                  left_torque_nm=tau0.tolist(),right_torque_nm=tau.tolist(),
                                  torque_jump_nm=jump.tolist(),inertia_residual_nm=error))
            if j==n:
                previous=p,v,acc,tau
    rows=[]
    extrema_array=np.array(extrema_by_segment)
    torques=np.array(torques)
    for axis,joint in enumerate(arm.actuated_joints()):
        bounds=extrema_array[:,axis]
        observed=[bounds[:,0,0].min(),bounds[:,0,1].max(),np.abs(bounds[:,1]).max(),np.abs(bounds[:,2]).max()]
        archived=control["joints"][axis]
        if joint.name!=archived["joint"] or not np.allclose(observed,[archived[k] for k in
                ("min_q_rad","max_q_rad","speed_rad_s","acceleration_rad_s2")],atol=1e-12,rtol=0):
            raise ValueError("Archived slope control differs")
        index=int(np.argmax(np.abs(torques[:,axis])))
        tau=float(torques[index,axis])
        rows.append(dict(joint=joint.name,signed_peak_nm=tau,limit_nm=limits[axis],margin_nm=limits[axis]-abs(tau),
                         **sites[index]))
    if len(sites)!=control["sites"]:
        raise ValueError("Sample roster differs")
    return dict(sites=len(sites),passes=all(r["margin_nm"]>=0 for r in rows),joint_peaks=rows,
                limiting_joint=min(rows,key=lambda r:r["margin_nm"])["joint"],internal_knots=jumps)


def study():
    archive=frozen("embodiment-fixture-slopes-v1.json",SLOPES_SHA)
    feed=frozen("embodiment-fixture-feedforward-v1.json",FEEDFORWARD_SHA)
    spec=load_spec((ROOT/"embodiment-task-family-v1.json").read_bytes())
    arms={r:(c["design_sha256"],arm) for r,c,arm in frozen_arms()}
    cells=[]
    for old in archive["cases"]:
        identity={k:old[k] for k in ("task_id","task_sha256","role","design_sha256","payload_kg")}
        if old["task_id"] not in DEVELOPMENT_IDS:
            raise ValueError("Unexpected development task")
        task=next(t for t in spec["tasks"] if t["task_sha256"]==old["task_sha256"] and t["task_id"]==old["task_id"])
        source=next(c for c in feed["cases"] if all(c[k]==v for k,v in identity.items()))
        sha,arm=arms[old["role"]]
        if sha!=old["design_sha256"]:
            raise ValueError("Design mismatch")
        if old["status"]!="evaluated":
            cells.append(dict(**identity,status="unassessed"))
            continue
        duration=spec["reference"]["transfer_s"]
        q=np.array([r["q_rad"] for r in source["command_ik"]])
        times=np.linspace(0.,duration,len(q))
        ends=waypoints(*[(k,task[k]["position_m"],task[k]["extrinsic_xyz_deg"]) for k in ("start","finish")],1)
        fd=np.gradient(q,times,axis=0)
        fd[[0,-1]]=0.
        rates=[np.linalg.lstsq(geometric_jacobian(arm,p),task_twist(*ends,t/duration,duration),rcond=None)[0]
               for p,t in zip(q,times,strict=True)]
        cell=dict(**identity,status="evaluated")
        for key,slopes in (("finite_difference",fd),("task_jacobian",rates)):
            cell[key]=analyze(arm,q,times,slopes,old["payload_kg"],spec["controller"]["known_payload_center_tool_m"],
                              spec["qualification"]["output_limits_nm"],
                              spec["qualification"]["sampled_load_subdivisions_per_segment"],old[key])
        cells.append(cell)
    return dict(schema="daedalus.fixture_slope_load.v1",split="development",slope_sha256=SLOPES_SHA,
                feedforward_sha256=FEEDFORWARD_SHA,manifest_sha256=MANIFEST_SHA256,cases=cells,
                scope="Ideal rigid link and eccentric point payload inverse dynamics. Margins against declared "
                      "joint output torque at sampled sites including both knot sides. Jumps use right minus left "
                      "limits of each cubic, with no assertion of actuator bandwidth or continuous-time peak. "
                      "No friction, transmission or flexible dynamics.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
