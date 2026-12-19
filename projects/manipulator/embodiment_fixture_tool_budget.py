"""Linearized tool-origin displacement under a shared forearm rotational support."""
import json
import numpy as np
from core.assembly import forward_kinematics
from core.materials import get_material
from .embodiment_fixture_body_budget import response, tip_response, loads, bounds, value, MAX
from .embodiment_fixture_trace_budget import CANDIDATE_SHA,SOURCE,ROOT,frozen,frozen_arms,load_spec

BODY_SHA="934a45791c7dc1f99362b402a1a7bf427e2186b212f4fc91eb37af03d02f0581"


def propagate(end,root_end,slope,moment,lever):
    turn=np.cross(slope,lever)
    root_turn=np.cross([0.,moment[1],moment[2]],lever)
    return np.r_[0.,end]+turn,np.r_[0.,root_end]+root_turn,turn,root_turn


def study():
    prior=frozen("embodiment-fixture-body-budget-v1.json",BODY_SHA)
    trace=frozen("embodiment-fixture-tracked-load-v1.json",CANDIDATE_SHA)
    src=frozen("embodiment-fixture-joint-compliance-v1.json",SOURCE)
    clamp=next(r["planes"] for r in src["cases"] if r["root_model"]=="rigid")
    choice,arm=next((c,a) for r,c,a in frozen_arms() if r==trace["role"])
    if not choice["design_sha256"]==trace["design_sha256"]==prior["design_sha256"]==src["design_sha256"]:
        raise ValueError("Unexpected design")
    link=arm.link("forearm")
    length=link.length_m
    prop=link.genome.section_properties()
    e=get_material(link.genome.material_id).axial_modulus_pa()
    ei=(e*prop.i_y_m4,e*prop.i_x_m4)
    ga=length/clamp["deflection_y"]["shear_m_per_n"]
    spec=load_spec((ROOT/"embodiment-task-family-v1.json").read_bytes())
    rows=[]
    for s in trace["states"]:
        q,v,acc=(np.array(s[k]) for k in ("q_rad","velocity_rad_s","acceleration_rad_s2"))
        row=loads(arm,q,v,acc,trace["physical_payload_kg"],spec["controller"]["known_payload_center_tool_m"])
        end,root_end,m=response(length,*ei,ga,row)
        slope,_=tip_response(length,*ei,row)
        fk=forward_kinematics(arm,q)
        frame=fk.link_transforms["forearm"]
        lever=frame[:3,:3].T@(fk.tool[:3,3]-frame[:3,3])-np.array([length,0.,0.])
        a,b,turn,root_turn=propagate(end,root_end,slope,m,lever)
        rows.append((bounds(a,b,prior["budget_m"]),a,b,dict(tick=s["tick"],time_s=s["time_s"],
                     end_to_tool_local_m=lever.tolist(),end_translation_yz_m=end.tolist(),section_rotation_rad=slope.tolist(),
                     lever_translation_m=turn.tolist(),root_end_coefficient_yz_nm2=root_end.tolist(),
                     root_lever_coefficient_nm2=root_turn.tolist(),rigid_tool_m=a.tolist(),root_tool_coefficient_nm2=b.tolist())))
    periods={}
    for name,group in (("transfer",rows[:384]),("hold",rows[384:]),("entire_trace",rows)):
        end_k=prior["periods"][name]["minimum_nm_rad"]
        def peak(k):
            result,witness=max(((float(np.linalg.norm(a if k is None else a+b/k)),w) for _,a,b,w in group),
                               key=lambda r:r[0])
            return dict(tool_displacement_m=result,witness=witness)
        rigid=peak(None)
        impossible=[w for interval,a,b,w in group if interval is None]
        result=dict(rigid_clamp_peak=rigid,forearm_end_minimum_nm_rad=end_k,
                    peak_at_forearm_end_stiffness=peak(end_k),no_finite_solution_samples=len(impossible))
        if impossible:
            result.update(status="no_finite_solution",infeasible_witness=impossible[0])
        else:
            lo=max(r[0][0] for r in group)
            hi=min(r[0][1] for r in group)
            result.update(status="finite" if lo<=hi else "empty_intersection",
                          minimum_nm_rad=value(lo) if lo<=hi else None,maximum_nm_rad=value(hi) if lo<=hi and hi!=MAX else None)
        periods[name]=result
    return dict(schema="daedalus.fixture_tool_budget.v1",forearm_end_source_sha256=BODY_SHA,trace_sha256=CANDIDATE_SHA,
                design_sha256=choice["design_sha256"],budget_m=prior["budget_m"],periods=periods,
                scope="Tool frame origin, instantaneous nominal FK lever, first-order rotation of rigid downstream assembly. "
                      "Three-dimensional tool displacement including forearm transverse shear, bending and root rotation. "
                      "No axial strain, torsional twist, distal compliance or physical measurement.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
