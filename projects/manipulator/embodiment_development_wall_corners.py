"""Deterministic loaded-wall perturbations with exact nominal ancestry."""
import json
from itertools import product
import numpy as np
from core.materials import get_material
from physics.dynamics.equations import inverse_dynamics
from . import embodiment_development_loaded_pareto as prior

SOURCE=("embodiment-development-loaded-pareto-v1.json","f29031d4d35e47c573e78b17229021584aa07a362945684ec939237d4071713c")


def assess(parent,trace,offset):
    m=prior.prior.model
    original=m._changed_forearm_length(m.build_arm(),trace["forearm_change_m"])
    nominal=prior.replay.screen.section_arm(original,(50,70,parent["wall_mm"]))
    if m._digest(nominal.model_dump(mode="json"))!=parent["design_sha256"] or trace["design_sha256"]!=parent["design_sha256"]:
        raise ValueError("Nominal design mismatch")
    wall=parent["wall_mm"]+offset
    arm=prior.replay.screen.section_arm(nominal,(50,70,wall))
    link=arm.link("forearm")
    e=get_material(link.genome.material_id).axial_modulus_pa()
    props=link.genome.section_properties()
    beam=(link.length_m,e*props.i_y_m4,e*props.i_x_m4)
    elbow=next(i for i,j in enumerate(arm.actuated_joints()) if j.child=="forearm")
    samples=[]
    for r,d,s in zip(trace["rollout"],trace["dynamics"],parent["samples"],strict=True):
        if s["source_row_id"]!=r["row_id"] or d["source_row_id"]!=r["row_id"] or r["design_sha256"]!=parent["design_sha256"]:
            raise ValueError("Sample lineage mismatch")
        row=dict(step=r["step"],source_row_id=r["row_id"],effective=None)
        q=np.array(r["q_rad"])
        for mode in ("gravity","effective"):
            if mode=="effective" and d["dynamic_passes"] is None:
                continue
            v,a=(np.zeros_like(q),np.zeros_like(q)) if mode=="gravity" else (np.array(d["qd_rad_s"]),np.array(d["qdd_rad_s2"]))
            pm,g,c=prior.payload.point_terms(arm,q,v,.25,[0.,0.,0.])
            tau=inverse_dynamics(arm,q,v,a,2700.)+pm@a+g+c
            load=prior.prior.wrench(arm,q,v,a,.25,[0.,0.,0.])
            if abs(tau[elbow]-load["projected_elbow_output_nm"])>1e-8:
                raise ValueError("Independent elbow projection mismatch")
            response=prior.prior.beam.response(arm,beam,(q,v,a),.25,load,"effective")
            row[mode]=dict(peak_torque_nm=float(max(abs(tau))),peak_stress_pa=response["peak_stress_pa"],peak_tip_displacement_m=response["tip_displacement_m"])
            if offset==0 and any(not np.isclose(value,s[mode][key],atol=1e-14,rtol=1e-13) for key,value in row[mode].items()):
                raise ValueError("Nominal response mismatch")
        samples.append(row)
    return dict(parent_design_sha256=parent["design_sha256"],design_sha256=m._digest(arm.model_dump(mode="json")),
                nominal_wall_mm=parent["wall_mm"],offset_mm=offset,wall_mm=wall,mass_kg=link.mass_kg(2700.),
                **{k:max(s["effective"][k] for s in samples if s["effective"]) for k in prior.METRICS[1:]},samples=samples)


def study():
    read=prior.prior.geom.task.postures.prior.load
    baseline=read(*SOURCE)
    trace=read(*prior.payload.basis.SOURCE)
    if baseline["replay_sha256"]!=prior.payload.basis.SOURCE[1]:
        raise ValueError("Mismatched frozen replay")
    cases=[]
    unchanged=[]
    for p in baseline["cases"]:
        if p["design_sha256"] not in baseline["pareto_design_sha256"]:
            unchanged.append(p)
            continue
        c,=[c for c in trace["cases"] if c["design_sha256"]==p["design_sha256"]]
        cases.append([assess(p,c,offset) for offset in (-.1,0.,.1)])
    scenarios=[]
    for choice in product(*[[variants[0],variants[2]] for variants in cases]):
        scenarios.append(dict(corner_designs=[c["design_sha256"] for c in choice],
                              frontier_with_six_unchanged=prior.frontier([*choice,*unchanged]),
                              frontier_among_three=prior.frontier(choice)))
    result=dict(schema="daedalus.inspection_wall_corners.v1",source_sha256=SOURCE[1],motion_sha256=prior.payload.basis.SOURCE[1],
                cases=cases,scenarios=scenarios,scope="Illustrative independent wall endpoints, fixed outer dimensions, frozen unloaded motions and 250 g TCP point load. Six longer nominal alternatives unchanged. No probability, supplier tolerance, inter-corner bound, loaded tracking, allowable or hardware qualification.")
    return dict(result,content_sha256=prior.prior.model._digest(result))


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
