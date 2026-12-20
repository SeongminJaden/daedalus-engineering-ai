"""Illustrative hollow forearm section choices on an identical prescribed joint history."""
import json
import math
import numpy as np

from core.assembly import forward_kinematics
from core.materials import get_material
from .embodiment_fixture_tool_budget import BODY_SHA, CANDIDATE_SHA, ROOT, frozen, frozen_arms, loads, load_spec, response, tip_response, propagate, bounds, value, MAX
from .embodiment_fixture_wrench import DENSITY
from .embodiment_task_family import digest
from .embodiment_fixture_root_spring import BEAM_SHA

TOOL_SHA="821593fd6d74ea28ca867a5186ef8d367b043c74e1101b7728b97e12afff4d4f"
SECTIONS=((50,70,4),(50,70,6),(65,85,5),(80,100,6))


def section_arm(arm, dims):
    copy=arm.model_copy(deep=True)
    link=copy.link("forearm")
    w,h,t=(v/1000 for v in dims)
    link.genome.section=type(link.genome.section)(outer_width_m=w,outer_height_m=h,wall_thickness_m=t)
    return copy


def assess(arm,dims,trace,com,shear_factor_g,k,budget,*,observe=None):
    arm=section_arm(arm,dims)
    link=arm.link("forearm")
    prop=link.genome.section_properties()
    length=link.length_m
    e=get_material(link.genome.material_id).axial_modulus_pa()
    ei=(e*prop.i_y_m4,e*prop.i_x_m4)
    ga=shear_factor_g*prop.area_m2
    peaks={}
    lo,hi=1,MAX
    impossible=0
    for state in trace["states"]:
        q,v,a=(np.array(state[key]) for key in ("q_rad","velocity_rad_s","acceleration_rad_s2"))
        row=loads(arm,q,v,a,trace["physical_payload_kg"],com)
        end,root,m=response(length,*ei,ga,row)
        slope,_=tip_response(length,*ei,row)
        fk=forward_kinematics(arm,q)
        frame=fk.link_transforms["forearm"]
        lever=frame[:3,:3].T@(fk.tool[:3,3]-frame[:3,3])-np.array([length,0.,0.])
        static,coef,_,_=propagate(end,root,slope,m,lever)
        if observe is not None:
            observe(state,link,m,static,coef)
        interval=bounds(static,coef,budget)
        if interval is None:
            impossible+=1
        else:
            lo=max(lo,interval[0])
            hi=min(hi,interval[1])
        for name,vector in (("rigid",static),("specified_support",static+coef/k)):
            norm=float(np.linalg.norm(vector))
            if name not in peaks or peaks[name]["displacement_m"]<norm:
                peaks[name]=dict(displacement_m=norm,tool_vector_local_m=vector.tolist(),tick=state["tick"],
                                 time_s=state["time_s"],own_force_n=row["own_force_n"],own_root_moment_nm=row["own_root_moment_nm"])
    mass=link.mass_kg(DENSITY)
    inertias=[DENSITY*length*(prop.i_y_m4+prop.i_x_m4),
              DENSITY*length*prop.i_y_m4+mass*length**2/12,DENSITY*length*prop.i_x_m4+mass*length**2/12]
    feasible=not impossible and lo<=hi
    return dict(width_height_wall_mm=dims, mass_kg=mass,principal_inertias_at_com_kg_m2=inertias,
                peaks=peaks,no_finite_support_samples=impossible,finite_solution=feasible,
                minimum_nm_rad=value(lo) if feasible else None,maximum_nm_rad=value(hi) if feasible and hi!=MAX else None,
                specified_support_passes=bool(feasible and value(lo)<=k<=value(hi)))


def study():
    trace=frozen("embodiment-fixture-tracked-load-v1.json",CANDIDATE_SHA)
    prior=frozen("embodiment-fixture-tool-budget-v1.json",TOOL_SHA)
    mesh=frozen("embodiment-fixture-beam-convergence-v1.json",BEAM_SHA)
    choice,arm=next((c,a) for r,c,a in frozen_arms() if r==trace["role"])
    if choice["design_sha256"]!=trace["design_sha256"]:
        raise ValueError("Reference arm identity differs")
    com=load_spec((ROOT/"embodiment-task-family-v1.json").read_bytes())["controller"]["known_payload_center_tool_m"]
    old=prior["periods"]["entire_trace"]
    k=old["forearm_end_minimum_nm_rad"]
    cases=[assess(arm,dims,trace,com,mesh["shear_area_factor"]*mesh["assumed_isotropic_shear_modulus_pa"],k,prior["budget_m"]) for dims in SECTIONS]
    for case in cases:
        case["variant_sha256"]=digest([choice["design_sha256"],"forearm_width_height_wall_mm",case["width_height_wall_mm"]])
    for metric,key in (("rigid","rigid_clamp_peak"),("specified_support","peak_at_forearm_end_stiffness")):
        if not math.isclose(cases[0]["peaks"][metric]["displacement_m"],old[key]["tool_displacement_m"],rel_tol=1e-12):
            raise ValueError("Reference section failed replay")
    return dict(schema="daedalus.fixture_section_screen.v1",trace_source_sha256=CANDIDATE_SHA,reference_source_sha256=TOOL_SHA,
                shear_source_sha256=BEAM_SHA,reference_design_sha256=choice["design_sha256"],sample_count=len(trace["states"]),
                budget_m=prior["budget_m"],specified_support_nm_rad=k,cases=cases,
                scope="Explicit illustrative sections; width, height and wall in mm. Same 768 prescribed q, velocity and "
                      "acceleration states and FK. Recomputed forearm mass, inertia, distributed forces and rotary "
                      "couple, shear and bending. A redesigned arm need not track this path with the original torques. "
                      "No closed-loop replay, fit, collision, strength or hardware qualification.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
