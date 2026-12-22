"""Frozen-load wrist rib width screen with sampled replay at the first passing width."""
from collections import Counter
import json
import numpy as np
from . import embodiment_behavior_clone_detour_rib_load as load

step = load.step
prior = load.prior
SOURCE = ("embodiment-behavior-clone-detour-rib-load-v1.json",
          "c590903485e273c3bf1dde1a1b87d9c060b975f69a7f0afecf5c7afbf5045cdb")
WIDTHS_MM = (12., 12.25, 12.5, 13., 16., 20., 22., 54.)


def evaluate(width, channel, span, baseline, density, sites):
    pieces = step.local_solids(span)
    area = sum((x1-x0)*(y1-y0) for x0,x1,y0,y1 in pieces.values())
    mass_margin = baseline["residual_mass_g"] - (width-12)*area*density*1e-6
    margins = dict(mass_g=mass_margin, hub_half_width_mm=step.hub.HUB_HALF_MM-width/2,
                   channel_inner_half_width_mm=(channel[0]-2*channel[2]-width)/2)
    peaks = {}
    failed_sites = []
    for i, site in enumerate(sites):
        wrench = site["load"]
        failed = set()
        for name,c,n,d in load.cuts(span):
            stress = load.section(wrench["distal_force_n"],wrench["distal_tip_moment_nm"],c,n,d,width)
            for k, lim in load.LIMITS_PA.items():
                if k not in peaks or stress[k] > peaks[k]["value"]:
                    peaks[k] = dict(value=stress[k],site=i,cut=name)
                if stress[k] > lim:
                    failed.add(k)
        if failed:
            failed_sites.append(dict(site=i,failed=sorted(failed)))
    margins.update({k:lim-peaks[k]["value"] for k,lim in load.LIMITS_PA.items()})
    return dict(margins=margins,peaks=peaks, failed=[k for k,v in margins.items() if v<0],failed_sites=failed_sites)


def clearance(arm, paths, spans, width):
    names = [j.child for j in arm.ordered_joints()]
    other = names[names.index("forearm")+1]
    stats = {}
    for history, qs in paths.items():
        for tick,q in enumerate(qs):
            boxes,_ = step.hub.geometry.boxes(arm,q,names)
            c,r,h = boxes["forearm"]
            origin = c+r[:,0]*h[0]
            for wall, span in spans.items():
                for part,(x0,x1,y0,y1) in step.local_solids(span).items():
                    shape = origin+r@np.array([x0+x1,y0+y1,0])/2000,r,np.array([x1-x0,y1-y0,width])/2000
                    status,gap,_ = step.hub.classify(shape,boxes[other])
                    s = stats.setdefault(wall,{}).setdefault(part,dict(counts=Counter(),minimum=None))
                    s["counts"][status] += 1
                    if s["minimum"] is None or gap < s["minimum"]["margin_m"]:
                        s["minimum"] = dict(margin_m=gap,status=status,history=history,tick=tick)
    return stats


def study():
    src = prior.fb.dynamics.load(*SOURCE)
    baseline = prior.fb.dynamics.load(*load.SOURCE)
    bridge = prior.fb.dynamics.load(*step.hub.SOURCE)
    loads = prior.fb.dynamics.load(*prior.SOURCE)
    paths = prior.paths()
    if (src["source_sha256"] != load.SOURCE[1] or baseline["bridge_sha256"] != step.hub.SOURCE[1]
            or src["load_source_sha256"] != prior.SOURCE[1]
            or baseline["pose_sha256"] != {n:prior.fb.bc._digest(q) for n,q in paths.items()}):
        raise ValueError("Input provenance mismatch")
    def index(doc):
        return {(r["design_sha256"],tuple(r["channel_mm"])):r for r in doc["rows"]}
    old_mass, old_bridge = index(baseline), index(bridge)
    original = prior.grid.beam.replay.access.loaded.model.source.matched.inputs()[-2]
    rows = []
    for ref in src["rows"]:
        key = ref["design_sha256"],tuple(ref["channel_mm"])
        options, checked, replay = [], None, None
        if ref["cases"]:
            arm = prior.grid.beam.replay.structural.beam.section_arm(original,ref["dimensions_mm"])
            if prior.fb.bc._digest(arm.model_dump(mode="json")) != key[0]:
                raise ValueError("Design hash mismatch")
            spans = {k:v["rib_span_each_mm"] for k,v in old_bridge[key]["cases"].items()}
            for width in WIDTHS_MM:
                cases = {k:evaluate(width,key[1],s,old_mass[key]["cases"][k],bridge["density_kg_m3"],
                                    loads["sites"]) for k,s in spans.items()}
                if width == 12 and any(c["peaks"][m] != ref["cases"][k]["peaks"][m]
                                        for k,c in cases.items() for m in load.LIMITS_PA):
                    raise ValueError("Original stress replay differs")
                options.append(dict(width_mm=width,cases=cases,passes=all(not c["failed"] for c in cases.values())))
            checked = next((r["width_mm"] for r in options if r["passes"]),None)
            if checked is not None:
                replay = clearance(arm,paths,spans,checked)
        rows.append(dict(dimensions_mm=ref["dimensions_mm"],channel_mm=ref["channel_mm"],design_sha256=key[0],
            prior_failed=ref["prior_failed"],previous_mass_failures=ref["previous_mass_failures"],options=options,
            first_passing_tested_width_mm=checked, sampled_wrist_replay=replay))
    return prior.fb.bc.seal(dict(schema="daedalus.bc_detour_rib_width.v1",source_sha256=SOURCE[1],
        pose_sha256=baseline["pose_sha256"], load_source_sha256=prior.SOURCE[1],rows=rows,
        scope="Only local-Z width of stepped wrist rib varies. Gross solid mass with fixed density; original elbow "
        "and hardware unchanged. Fit requires centered rib within straight channel sidewalls and closed hub cube "
        "(boundary permitted; zero manufacturing allowance). Original nominal beam assumptions and eight distal "
        "wrenches retained. Only first passing tested width replayed against wrist stock at 48 Hz. "
        "No validation of real hub, corners, fastening, torsional shear, fatigue, continuous sweep or redesigned dynamics."))


if __name__ == "__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
