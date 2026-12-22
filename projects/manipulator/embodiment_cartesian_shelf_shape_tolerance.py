"""Screen bounded dimension corners under each shelf tube's frozen nominal peak loads."""
from itertools import product
import json
import math

import numpy as np
from . import embodiment_cartesian_shelf_shape_pareto as prior
from .embodiment_fixture_curvature import tip_response
from .embodiment_fixture_distributed import loads
from .embodiment_fixture_stress import corners

wall = prior.wall
SOURCE = ("embodiment-cartesian-shelf-shape-pareto-v1.json",
          "eb52c6141285e9e35e208f1e8287dbc285aba5436ad4449f931e61f860389c07")
OFFSETS = list(product((-.2,.2),repeat=3))
METRICS = ("stress_pa","deflection_m")


def properties(reference, dims):
    arm = wall.section_arm(reference,dims)
    link = arm.link("forearm")
    w,h,t = (round(x*10) for x in dims)  # integer tenths of a millimetre
    if min(w-2*t,h-2*t,t)<=0:
        raise ValueError("Invalid tube dimensions")
    area = (w*h-(w-2*t)*(h-2*t))*1e-8
    beam = wall.structure.section(arm)
    mass = area*beam["length_m"]*2700.
    if not math.isclose(mass,beam["mass_kg"],abs_tol=1e-14,rel_tol=0):
        raise ValueError("Analytic mass differs from CAD model")
    sec = link.genome.section_properties()
    return arm,dict(dims_mm=dims,design_sha256=wall.digest(arm.model_dump(mode="json")),area_m2=area,mass_kg=mass,
                    section_modulus_y_m3=2*sec.i_y_m4/(w*1e-4),section_modulus_z_m3=2*sec.i_x_m4/(h*1e-4),
                    inertia_centroid_kg_m2=wall.link_inertia(link,2700.).diagonal().tolist(),beam=beam)


def frozen_load(arm,witness):
    q,v,a=(np.array(witness[k]) for k in ("q_rad","qd_rad_s","qdd_rad_s2"))
    return loads(arm,q,v,a,0.,[0.,0.,0.])


def response(arm,section,stress_load,deflection_load):
    values=corners(arm.link("forearm"),stress_load["total_root_force_n"],stress_load["total_root_moment_nm"])
    b=section["beam"]
    _,tip=tip_response(b["length_m"],b["ei_y_nm2"],b["ei_z_nm2"],deflection_load)
    return dict(stress_pa=max(abs(x) for x in values.values()),deflection_m=float(np.linalg.norm(tip)))


def assess(cells):
    dim = tuple(map(int,cells[0]["shape_id"].split("x")))
    interfaces = [(0.,0.,0.),*OFFSETS]
    bc = wall.base.retime.policy.learned.bc
    ref = bc._changed_forearm_length(bc.build_arm(),.02)
    nominal,p = properties(ref,dim)
    sources,fields=[],[]
    for c in cells:
        if c["design_sha256"] != p["design_sha256"]:
            raise ValueError("Nominal section identity mismatch")
        for r in c["runs"]:
            a,b=(r["peaks"][k] for k in wall.refinement.METRICS)
            fields.append((frozen_load(nominal,a),frozen_load(nominal,b)))
            direct=response(nominal,p,*fields[-1])
            if not (math.isclose(direct["stress_pa"],a["peak_stress_pa"],rel_tol=1e-12)
                    and math.isclose(direct["deflection_m"],b["tip_displacement_m"],rel_tol=1e-12)):
                raise ValueError("Frozen load does not recover nominal response")
            sources.append(dict(policy=c["policy"],plant_hz=r["plant_hz"],failure=r["failure"],sites=r["sites"],
                                record_id=c["record_id"],reference_sha256=c["reference_sha256"],feedback_sha256=r["feedback_sha256"],
                                structural_sha256=r["structural_sha256"],peak_sha256=[wall.digest(a),wall.digest(b)],
                                load_sha256=[wall.digest(x) for x in fields[-1]]))
    samples=[]
    for offset in interfaces:
        dims=tuple(v+d for v,d in zip(dim,offset,strict=True))
        arm,s=properties(ref,dims)
        scores=[response(arm,s,*pair) for pair in fields]
        samples.append(dict(offset_mm=offset,section=s,responses=scores,
                            worst={k:max(v[k] for v in scores) for k in METRICS}))
    return dict(shape_id=cells[0]["shape_id"],sources=sources,nominal=samples[0],corners=samples[1:])


def compare(a,b):
    """Differences are taller minus shorter, after taking the worst policy/rate per part."""
    summary={}
    for k in METRICS:
        matched=[]; independent=[]
        for x,y in product(a["corners"],b["corners"]):
            row=dict(delta=y["worst"][k]-x["worst"][k],short_offset_mm=x["offset_mm"],tall_offset_mm=y["offset_mm"])
            independent.append(row)
            if x["offset_mm"]==y["offset_mm"]:
                matched.append(row)
        def stats(rows):
            return dict(taller_lower=sum(z["delta"]<0 for z in rows),ties=sum(z["delta"]==0 for z in rows),
                        taller_higher=sum(z["delta"]>0 for z in rows),minimum=min(rows,key=lambda z:z["delta"]),
                        maximum=max(rows,key=lambda z:z["delta"]))
        summary[k]=dict(matched=stats(matched),independent=stats(independent))
    return summary


def study():
    src=wall.base.retime.policy.segments.load(*SOURCE)
    groups={key:assess([c for c in src["cells"] if c["shape_id"]==key]) for key in sorted({c["shape_id"] for c in src["cells"]})}
    comparisons={str(t):compare(groups[f"50x70x{t}"],groups[f"40x80x{t}"]) for t in (2,4)}
    return dict(schema="daedalus.cartesian_shelf_shape_tolerance.v1",sources={**src["sources"],SOURCE[0]:SOURCE[1]},
                task_id=src["task_id"],split=src["split"],density_kg_m3=2700.,dimension_order=["width","height","wall"],
                corner_offsets_mm=[-.2,.2],groups=groups,comparisons=comparisons,
                scope="Illustrative independent dimension endpoints, no manufacturing distribution. Nominal root wrench retained for stress; "
                      "entire original distributed and distal load retained for deflection. Changed mass/inertia recorded, no dynamic replay. "
                      "Evaluated at each nominal peak witness only; corner extrema do not certify all intermediate dimensions, motion peaks, fit or strength.")


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
