"""Forearm-end compliance including distributed self loading and cross-section couples."""
import json
import numpy as np

from core.materials import get_material
from .embodiment_fixture_curvature import EX,tip_response
from .embodiment_fixture_distributed import loads
from .embodiment_fixture_moment_budget import MAX,bounds,value
from .embodiment_fixture_trace_budget import CANDIDATE_SHA,SOURCE,ROOT,frozen,frozen_arms,load_spec
from .embodiment_fixture_wrench import wrench

PRIOR="398a7dc46e95464416ecdb275a2946e22ee2ec5abeaec7ef12b588da602a6375"


def response(length,ei_y,ei_z,shear,row):
    f0,gradient,couple,f,m=(np.asarray(row[k]) for k in ("force_at_root_n_m","force_gradient_n_m2",
                            "intrinsic_couple_nm_per_m","distal_force_n","distal_tip_moment_nm"))
    # Integral of shear force along the span equals the first moment of the line
    # force plus L times the tip force. A pure applied couple has no shear force.
    first=length*f+length**2*f0/2+length**3*gradient/3
    moment=m+np.cross(EX,first)+length*couple
    _,bend=tip_response(length,ei_y,ei_z,row)
    displacement=bend[1:]+first[1:]/shear
    spring=length*np.array([moment[2],-moment[1]])
    return displacement,spring,moment


def study():
    prior=frozen("embodiment-fixture-moment-budget-v1.json",PRIOR)
    trace=frozen("embodiment-fixture-tracked-load-v1.json",CANDIDATE_SHA)
    src=frozen("embodiment-fixture-joint-compliance-v1.json",SOURCE)
    clamp=next(r["planes"] for r in src["cases"] if r["root_model"]=="rigid")
    choice,arm=next((c,a) for r,c,a in frozen_arms() if r==trace["role"])
    if not choice["design_sha256"]==trace["design_sha256"]==src["design_sha256"]:
        raise ValueError("Unexpected design")
    link=arm.link("forearm")
    length=link.length_m
    prop=link.genome.section_properties()
    e=get_material(link.genome.material_id).axial_modulus_pa()
    ga=length/clamp["deflection_y"]["shear_m_per_n"]
    spec=load_spec((ROOT/"embodiment-task-family-v1.json").read_bytes())
    com=spec["controller"]["known_payload_center_tool_m"]
    budget=prior["budget_m"]
    rows=[]
    max_error=0.
    for s in trace["states"]:
        args=[np.array(s[k]) for k in ("q_rad","velocity_rad_s","acceleration_rad_s2")]
        args.extend([trace["physical_payload_kg"],com])
        row=loads(arm,*args)
        a,b,m=response(length,e*prop.i_y_m4,e*prop.i_x_m4,ga,row)
        ref=wrench(arm,*args)["effective_moment_nm"]
        error=float(np.max(np.abs(m-ref)))
        if not error<1e-9:
            raise ValueError("Root moment disagrees with independent rigid-body wrench")
        max_error=max(max_error,error)
        rows.append((bounds(a,b,budget),dict(time_s=s["time_s"],tick=s["tick"],root_moment_nm=m.tolist(),
                     rigid_displacement_m=a.tolist(),root_coefficient_nm2=b.tolist(),integrated_rotary_couple_nm=(length*np.array(row["intrinsic_couple_nm_per_m"])).tolist())))
    periods={}
    for name,group in (("transfer",rows[:384]),("hold",rows[384:]),("entire_trace",rows)):
        old=prior["periods"][name]["minimum_nm_rad"]
        missing=next((site for interval,site in group if interval is None),None)
        if missing:
            periods[name]=dict(status="no_finite_solution",witness=missing,distal_only_nm_rad=old)
            continue
        low,w=max(group,key=lambda row:row[0][0])
        high,z=min(group,key=lambda row:row[0][1])
        ok=low[0]<=high[1]
        periods[name]=dict(status="finite" if ok else "empty_intersection",minimum_nm_rad=value(low[0]) if ok else None,
                           maximum_nm_rad=value(high[1]) if ok and high[1]!=MAX else None,lower_witness=w,
                           upper_witness=z if high[1]!=MAX else None,distal_only_nm_rad=old,
                           increase_nm_rad=value(low[0])-old if ok else None)
    return dict(schema="daedalus.fixture_body_budget.v1",source_sha256=CANDIDATE_SHA,distal_source_sha256=PRIOR,
                compliance_source_sha256=SOURCE,design_sha256=choice["design_sha256"],budget_m=budget,
                sample_count=len(rows),max_root_moment_component_error_nm=max_error,periods=periods,
                scope="Paired rigid-state equivalent-static loading on [0,4) s. Distal wrench, affine forearm body "
                      "force and distributed rotary couple. Beam-end transverse bending, shear and root rotation "
                      "only. Omits axial displacement, torsional twist, elastic dynamics and hardware validation.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
