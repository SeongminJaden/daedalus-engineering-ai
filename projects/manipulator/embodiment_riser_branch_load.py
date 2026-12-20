"""Loaded inverse dynamics and sampled structural response of the pinned 1→4 spline."""
import json
import numpy as np
from scipy.interpolate import CubicHermiteSpline

from . import embodiment_riser_branch_spline as prior
from .embodiment_fixture_slope_load import analyze
from .embodiment_intermediate_wall import screen

PARENT="embodiment-riser-branch-spline-v1.json"
PARENT_SHA="b20c7e2e4d276dd38ae0cecbfa65fe64f7e1d13c8c84de36bfe095be1ebbf5d7"


def states(spline,n):
    rows=[]
    for i,h in enumerate(np.diff(spline.x)):
        a,b,c,d=spline.c[:,i]
        for j in range(n+1):
            x=j*h/n
            rows.append(dict(tick=len(rows),time_s=float(spline.x[i]+x),segment=i,subdivision=j,reference_index=i*n+j,
                             q_rad=(((a*x+b)*x+c)*x+d).tolist(),velocity_rad_s=((3*a*x+2*b)*x+c).tolist(),
                             acceleration_rad_s2=(6*a*x+2*b).tolist()))
    return rows


def study():
    ep=prior.ep
    peak=ep.peak
    src=peak.ref.frozen(PARENT,PARENT_SHA)
    origin=peak.ref.frozen(prior.continuation.branches.PARENT,prior.continuation.branches.PARENT_SHA)
    manifest,protocol=ep.cmds.qualification.assets()
    task,=(t for t in manifest["tasks"] if t["task_sha256"]==src["task_sha256"]==origin["task_sha256"])
    _,design,base=next(t for t in ep.cmds.qualification.frozen_arms() if t[0]=="candidate")
    if design["design_sha256"]!=protocol["embodiment"]["reference_candidate_sha256"]:
        raise ValueError("Frozen candidate identity mismatch")
    arm=peak.beam.section_arm(base,origin["section_mm"])
    q,t,v=(np.array(src[k]) for k in ("q_rad","times_s","rates_rad_s"))
    n=prior.SUBDIVISIONS
    roster=states(CubicHermiteSpline(t,q,v),n)
    ctrl=dict(sites=len(roster),joints=[dict(joint=r["name"],min_q_rad=r["min_rad"],max_q_rad=r["max_rad"],
              speed_rad_s=r["peak_speed_rad_s"],acceleration_rad_s2=r["peak_accel_rad_s2"]) for r in src["joints"]])
    mass,com=origin["physical_payload_kg"],origin["payload_com_tool_m"]
    torque=analyze(arm,q,t,v,mass,com,protocol["output_torque_limits_nm"],n,ctrl)
    targets=ep.cmds.qualification.waypoints(*[(k,task[k]["position_m"],task[k]["extrinsic_xyz_deg"]) for k in ("start","finish")],(len(t)-1)*n)
    samples=[]
    k=origin["effective_support_nm_rad"]
    def capture(state,link,moment,static,coef):
        i=state["reference_index"]
        frame=peak.beam.forward_kinematics(arm,state["q_rad"])
        residual=frame.tool[:3,3]-targets[i]["position_base_m"]
        deform=frame.link_transforms["forearm"][:3,:3]@(static+coef/k)
        fk=float(np.linalg.norm(residual))
        if abs(fk-src["samples"][i]["position_error_m"])>1e-13:
            raise ValueError("Rigid FK residual differs from pinned spline")
        samples.append(dict(segment=state["segment"],subdivision=state["subdivision"],reference_index=i,time_s=state["time_s"],
                            rigid_fk_error_m=fk,deformation_m=float(np.linalg.norm(deform)),deformation_base_m=deform.tolist(),
                            rigid_residual_base_m=residual.tolist(),one_way_loaded_error_m=float(np.linalg.norm(residual+deform)),
                            gravity_only_m=src["samples"][i]["static_displacement_m"]))
    mesh=peak.ref.frozen("embodiment-fixture-beam-convergence-v1.json",peak.BEAM_SHA)
    response=peak.beam.assess(base,origin["section_mm"],dict(states=roster,physical_payload_kg=mass),com,
                              mesh["shear_area_factor"]*mesh["assumed_isotropic_shear_modulus_pa"],k,origin["limit_m"],observe=capture)
    support=screen(response["minimum_nm_rad"],response["maximum_nm_rad"]) if response["finite_solution"] else None
    extrema={key:max(samples,key=lambda r:r[key]) for key in ("deformation_m","one_way_loaded_error_m","rigid_fk_error_m","gravity_only_m")}
    limits=protocol["limits"]
    return dict(schema="daedalus.riser_branch_load.v1",use="exploratory_reuse",parent_sha256=PARENT_SHA,branch=src["branch"],
                task_sha256=src["task_sha256"],physical_payload_kg=mass,payload_com_tool_m=com,section_mm=origin["section_mm"],
                limits=limits,effective_support_nm_rad=k,output_torque_limits_nm=protocol["output_torque_limits_nm"],duration_s=src["duration_s"],
                samples=samples,peaks=extrema,torque=torque,support=support,
                checks=dict(sampled_output_torque=torque["passes"],sampled_deformation=extrema["deformation_m"]["deformation_m"]<=limits["displacement_limit_m"],
                            support_margin=support is not None and support["status_at_common_rating"]=="verified"),
                scope="Prescribed rigid trajectory with offset point payload. Each interior knot has left and right accelerations. "
                      "Static and inertial loads produce equivalent-static deformation. Rigid interpolation residuals are separate. "
                      "Sampled loads do not establish continuous peaks, closed-loop tracking, collision clearance or hardware ratings.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
