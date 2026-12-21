"""Preliminary rectangular tube sizing on eight archived response-peak load cases."""
from itertools import product
import json

import numpy as np
from core.materials import get_material
from . import embodiment_behavior_clone_detour_two_structure as prior

SOURCE=("embodiment-behavior-clone-detour-two-structure-v1.json",
        "a2afbae2d46e47ec57ce00e2a878a544c6498c05d00308d3e3cc77074bffca43")
beam=prior.beam
CAPS=dict(forearm_mass_kg=.20,peak_stress_pa=150000.,tip_displacement_m=.65e-6)


def frozen_loads(original,data):
    sites=[]
    for name,cases in data["cases"].items():
        wall=int(name[0])
        arm=beam.replay.structural.beam.section_arm(original,(50,70,wall))
        if beam.fb.bc._digest(arm.model_dump(mode="json"))!=cases["225"]["plant_sha256"]:
            raise ValueError("Unverified source geometry")
        for key,row in cases.items():
            for metric,w in row["peak_witnesses"].items():
                sample=w["sample"]
                state=[np.asarray(sample[k]) for k in ("q_rad","v_rad_s","a_rad_s2")]
                load=beam.beam.inertia.distributed.loads(arm,*state,row["plant_payload_kg"],[0.,0.,0.])
                sites.append(dict(wall_mm=wall,physical_payload_g=int(key),metric=metric,substep=w["substep"],
                                  source_trace_sha256=row["trace_sha256"],archived_value=sample[metric],load=load))
    return sites


def assess(original,dims,sites):
    arm=beam.replay.structural.beam.section_arm(original,dims)
    link=arm.link("forearm")
    section=link.genome.section_properties()
    modulus=get_material(link.genome.material_id).axial_modulus_pa()
    values=[]
    for i,site in enumerate(sites):
        load=site["load"]
        _,tip=beam.beam.tip_response(link.length_m,modulus*section.i_y_m4,modulus*section.i_x_m4,load)
        signed=beam.beam.corners(link,load["total_root_force_n"],load["total_root_moment_nm"])
        r=dict(site=i,peak_stress_pa=max(map(abs,signed.values())),tip_displacement_m=float(np.linalg.norm(tip)))
        metric=site["metric"]
        if dims==(50,70,site["wall_mm"]) and not np.isclose(r[metric],site["archived_value"],rtol=1e-12,atol=0.):
            raise ValueError("Original section fails to reproduce the archived peak")
        values.append(r)
    peaks={k:max(values,key=lambda r:r[k]) for k in ("peak_stress_pa","tip_displacement_m")}
    metrics=dict(forearm_mass_kg=link.mass_kg(beam.replay.structural.beam.RHO),**{k:r[k] for k,r in peaks.items()})
    margins={k:limit-metrics[k] for k,limit in CAPS.items()}
    if not np.isfinite(list(margins.values())).all():
        raise ValueError("Nonfinite response")
    return dict(dimensions_mm=list(dims),design_sha256=beam.fb.bc._digest(arm.model_dump(mode="json")),
                metrics=metrics,margins=margins,failed=[k for k,v in margins.items() if v<0],
                governing_site={k:r["site"] for k,r in peaks.items()},site_responses=values)


def study():
    data=beam.fb.dynamics.load(*SOURCE)
    original=beam.replay.structural.beam.split.model.source.matched.inputs()[-2]
    sites=frozen_loads(original,data)
    link=original.link("forearm")
    dims=product((40,50,60,70),(60,70,80,90,100),(1.4,1.6,1.8,2.,2.2,2.4,2.6,2.8,3.))
    rows=[assess(original,d,sites) for d in dims]
    envelopes={}
    for label,width,height in (("original",50,70),("illustrative_expanded",70,100)):
        inside=[r for r in rows if r["dimensions_mm"][0]<=width and r["dimensions_mm"][1]<=height]
        passing=[r for r in inside if not r["failed"]]
        lightest=min((r["metrics"]["forearm_mass_kg"] for r in passing),default=None)
        envelopes[label]=dict(outer_width_limit_mm=width,outer_height_limit_mm=height,
            candidates=len(inside),passing=len(passing),minimum_mass_kg=lightest,
            lightest_dimensions_mm=[r["dimensions_mm"] for r in passing if r["metrics"]["forearm_mass_kg"]==lightest])
    return beam.fb.bc.seal(dict(schema="daedalus.bc_detour_section_grid.v1",source_sha256=SOURCE[1],
        original_sha256=beam.fb.bc._digest(original.model_dump(mode="json")),length_m=link.length_m,material_id=link.genome.material_id,
        cap=CAPS,sites=sites,candidates=rows,envelopes=envelopes,
        scope="Unrotated centered uniform tube with the same elbow clamp, centerline, length and end transforms. "
              "Full distributed loads (including original tube inertia and self-weight) frozen at the original "
              "stress and deflection witnesses on each wall and payload. New section properties and tube mass only. "
              "No verified mounting faces, adapter mass, envelope clearance, buckling, manufacturability or material "
              "allowable. Other times may govern; this grid does not qualify a redesigned detour."))


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,separators=(",",":"),allow_nan=False))
