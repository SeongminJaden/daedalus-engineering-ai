"""Sampled joint-output inverse dynamics for four alternate forearm stocks."""
import json
import numpy as np

from physics.dynamics.equations import inverse_dynamics
from .embodiment_forward import point_terms
from .embodiment_fixture_section_screen import SECTIONS,section_arm,DENSITY
from .embodiment_fixture_trace_budget import CANDIDATE_SHA,ROOT,frozen,frozen_arms,load_spec

SECTION_SHA="15411de840090b41434d9e68798a03b39e196d84ccdfddd69bc7ff66cb7140c4"


def study():
    trace=frozen("embodiment-fixture-tracked-load-v1.json",CANDIDATE_SHA)
    stocks=frozen("embodiment-fixture-section-screen-v1.json",SECTION_SHA)
    spec=load_spec((ROOT/"embodiment-task-family-v1.json").read_bytes())
    mass=spec["evaluator_only"]["physical_payload_kg"]
    com=spec["controller"]["known_payload_center_tool_m"]
    limits=np.array(spec["qualification"]["output_limits_nm"])
    choice,reference=next((c,a) for r,c,a in frozen_arms() if r==trace["role"])
    if (not choice["design_sha256"]==trace["design_sha256"]==stocks["reference_design_sha256"]
            or mass!=trace["physical_payload_kg"] or trace["joint_names"]!=[j.name for j in reference.actuated_joints()]):
        raise ValueError("Reference design, joint order or payload mismatch")
    if np.any(limits<=0) or not np.isfinite(limits).all():
        raise ValueError("Invalid output limits")
    cases=[]
    maximum_error=0.
    for dims,stock in zip(SECTIONS,stocks["cases"],strict=True):
        arm=section_arm(reference,dims)
        if list(dims)!=stock["width_height_wall_mm"] or arm.link("forearm").mass_kg(DENSITY)!=stock["mass_kg"]:
            raise ValueError("Section differs from frozen screen")
        peaks={}
        violations=np.zeros(arm.dof,dtype=int)
        for s in trace["states"]:
            q,v,a=(np.array(s[k]) for k in ("q_rad","velocity_rad_s","acceleration_rad_s2"))
            pm,g,c=point_terms(arm,q,v,mass,com)
            payload=pm@a+g+c
            links=inverse_dynamics(arm,q,v,a,DENSITY)
            tau=links+payload
            if dims==SECTIONS[0]:
                maximum_error=max(maximum_error,float(np.max(np.abs(tau-s["applied_nm"]))))
            violations+=np.abs(tau)>limits
            for i,name in enumerate(trace["joint_names"]):
                margin=float(limits[i]-abs(tau[i]))
                if name not in peaks or margin<peaks[name]["margin_nm"]:
                    peaks[name]=dict(margin_nm=margin,limit_nm=float(limits[i]),signed_demand_nm=float(tau[i]),
                                     arm_nm=float(links[i]),payload_nm=float(payload[i]),tick=s["tick"],time_s=s["time_s"])
        cases.append(dict(width_height_wall_mm=dims,mass_kg=stock["mass_kg"],joint_peaks=peaks,
                          exceeded_sample_counts=violations.tolist(),passes_sampled_torque=bool(not violations.any()),
                          minimum_margin_joint=min(peaks,key=lambda k:peaks[k]["margin_nm"]),
                          specified_support_structural_pass=stock["specified_support_passes"],
                          minimum_support_nm_rad=stock["minimum_nm_rad"]))
    if maximum_error>1e-8:
        raise ValueError("Reference demands disagree with archived applied torque")
    return dict(schema="daedalus.fixture_section_drive.v1",trace_sha256=CANDIDATE_SHA,stock_sha256=SECTION_SHA,
                sample_count=len(trace["states"]),joint_order=trace["joint_names"],payload_kg=mass,payload_com_tool_m=com,
                reference_max_abs_error_nm=maximum_error,output_limits_nm=limits.tolist(),cases=cases,
                scope="Prescribed rigid states at 192 Hz. Includes link gravity and inertia and an offset point payload. "
                      "Six symmetric synthetic joint-output torque caps; no motor curve, rotor, gearbox loss or thermal rating. "
                      "No closed-loop retracking or continuous-time guarantee for redesigned sections.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
