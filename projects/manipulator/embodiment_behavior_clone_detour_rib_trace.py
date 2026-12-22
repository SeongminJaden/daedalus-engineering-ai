"""Full original 192 Hz trace screen of 12 and 12.5 mm wrist ribs."""
from concurrent.futures import ProcessPoolExecutor
import json
import numpy as np

from . import embodiment_behavior_clone_detour_rib_width as width

load = width.load
prior = width.prior
grid = prior.grid
route = grid.prior
SOURCE = ("embodiment-behavior-clone-detour-rib-width-v1.json",
          "758721f222c25ff8bcd84e504deccb1cf36c7a8a17da7611dc59d75643214332")


def responses(f, m, span, w, stages):
    peaks = {}
    failed = {k:np.zeros(len(f),dtype=bool) for k in load.LIMITS_PA}
    for name,c,n,d in load.cuts(span):
        transverse = 1-n
        shifted = m + np.cross(-np.array(c)*.001, f)
        depth, breadth = d*.001, w*.001
        area = depth*breadth
        values = dict(normal_pa=abs(f[:,n])/area + 6*(abs(shifted[:,2])/(breadth*depth**2)
                      + abs(shifted[:,transverse])/(depth*breadth**2)),
                      transverse_shear_pa=1.5*np.hypot(f[:,transverse],f[:,2])/area)
        for k,v in values.items():
            failed[k] |= v > load.LIMITS_PA[k]
            i = int(np.argmax(v))
            if k not in peaks or v[i] > peaks[k]["value"]:
                stage = next(s for s,r in stages.items() if r["first_substep"] <= i < r["end_substep_exclusive"])
                peaks[k] = dict(value=float(v[i]),substep=i,time_s=i/192,stage=stage,cut=name,
                                wrist_force_n=f[i].tolist(),wrist_moment_nm=m[i].tolist())
    return dict(peaks=peaks,failed_substeps={k:int(np.sum(v)) for k,v in failed.items()},
                passes=not any(v.any() for v in failed.values()))


def run(args):
    wall, payload, specs = args
    name, key = f"{wall}mm", str(payload)
    records = {}
    for stage, source in route.SOURCES.items():
        case = prior.fb.dynamics.load(*source)["cases"][name][key]
        records[stage] = case["motion" if stage in ("outbound","inbound") else "hold"]
    physical_mass = payload/1000
    trace = route.beam.reconstruct(wall,records,physical_mass)
    ref = prior.fb.dynamics.load(*grid.SOURCE)["cases"][name][key]
    for field in ("trace_sha256","plant_sha256","stages","final_state"):
        if ref[field] != trace[field]:
            raise ValueError("Reconstructed trace differs: "+field)
    samples = trace["samples"]
    base = prior.grid.beam.replay.access.loaded.model.source.matched.inputs()[-2]
    arm = prior.grid.beam.replay.structural.beam.section_arm(base,(50,70,wall))
    force, moment = [], []
    for s in samples:
        state = [np.array(s[k]) for k in ("q_rad","v_rad_s","a_rad_s2")]
        wrench = grid.beam.beam.inertia.distributed.loads(arm,*state,physical_mass,[0.,0.,0.])
        force.append(wrench["distal_force_n"])
        moment.append(wrench["distal_tip_moment_nm"])
    f,m = np.array(force),np.array(moment)
    if not (np.isfinite(f).all() and np.isfinite(m).all()):
        raise ValueError("Nonfinite archived wrench")
    for site in prior.fb.dynamics.load(*prior.SOURCE)["sites"]:
        if (site["wall_mm"],site["physical_payload_g"]) == (wall,payload):
            i = site["substep"]
            if force[i] != site["load"]["distal_force_n"] or moment[i] != site["load"]["distal_tip_moment_nm"]:
                raise ValueError("Wrist wrench differs at original load witness")
    return dict(case=f"{name}_{key}",original_wall_mm=wall,payload_g=payload, trace_sha256=trace["trace_sha256"],
                plant_sha256=trace["plant_sha256"],sample_count=len(f),stages=trace["stages"],
                evaluated=[dict(design_sha256=design,wall_case=k,width_mm=w,
                                **responses(f,m,span,w,trace["stages"]))
                           for design,k,span in specs for w in (12.,12.5)])


def study():
    src = prior.fb.dynamics.load(*SOURCE)
    b = prior.fb.dynamics.load(*width.step.hub.SOURCE)
    by_key = {(r["design_sha256"],tuple(r["channel_mm"])):r for r in b["rows"]}
    specs = []
    for row in src["rows"]:
        if row["first_passing_tested_width_mm"] is not None:
            for k,v in by_key[(row["design_sha256"],tuple(row["channel_mm"]))]["cases"].items():
                specs.append((row["design_sha256"],k,v["rib_span_each_mm"]))
    with ProcessPoolExecutor(max_workers=2) as pool:
        cases=list(pool.map(run,[(wall,p,specs) for wall in (2,3) for p in (225,275)]))
    return prior.fb.bc.seal(dict(schema="daedalus.bc_detour_rib_trace.v1",source_sha256=SOURCE[1],
        bridge_sha256=width.step.hub.SOURCE[1], original_trace_archive_sha256=grid.SOURCE[1],
        stage_archives={k:s[1] for k,s in route.SOURCES.items()},limits_pa=load.LIMITS_PA,cases=cases,
        scope="Pin original rigid traces and eight original load witnesses. Instantaneous wrist wrenches at "
        "every right-hand plant substep start for original 2/3 mm plants carrying 225/275 g. Candidate geometry "
        "changes only nominal rib section response; assumes clamped seat and full wrist wrench. No remodeled "
        "inertia, torsional stress, concentrations, vibration, intersample bound or physical strength qualification."))


if __name__ == "__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
