"""One-piece stepped wrist rib on the archived mass-feasible combinations."""
from collections import Counter
import json
import numpy as np

from . import embodiment_behavior_clone_detour_hub as hub

SOURCE = ("embodiment-behavior-clone-detour-hub-v1.json",
          "a5323c257a4446dfdc1c6c820d64786bb84c717fdb72111d3ab20ef994792bc8")
SHIFT_MM = 4.
CONNECTOR_BOTTOM_MM = -8.
CONNECTOR_TOP_MM = -5.


def local_solids(span):
    # x and y extents relative to the wrist origin; z centered, 12 mm total.
    half = hub.bridge.RIB_AXIAL_MM / 2
    return {
        "outer": (-SHIFT_MM-half, -SHIFT_MM+half, -span, -hub.HUB_HALF_MM),
        "inner_leg": (-SHIFT_MM-half, -SHIFT_MM+half, -hub.HUB_HALF_MM, CONNECTOR_BOTTOM_MM),
        "connector": (-SHIFT_MM-half, half, CONNECTOR_BOTTOM_MM, CONNECTOR_TOP_MM),
        "axis_leg": (-half, half, CONNECTOR_TOP_MM, 0.),
    }


def replay(arm, paths, cases, density, baseline):
    names = [j.child for j in arm.ordered_joints()]
    wrist = names[names.index("forearm") + 1]
    rows = {}
    solids = {}
    for wall, case in cases.items():
        span = case["rib_span_each_mm"]
        solids[wall] = local_solids(span)
        volume = sum((x1-x0)*(y1-y0)*hub.bridge.RIB_WIDTH_MM for x0,x1,y0,y1 in solids[wall].values())
        added = (volume-span*hub.bridge.RIB_AXIAL_MM*hub.bridge.RIB_WIDTH_MM)*density*1e-6
        rows[wall] = dict(additional_rib_mass_g=added, assembled_mass_g=case["assembled_mass_g"]+added,
                          residual_mass_g=case["residual_mass_g"]-added, parts={},
                          baseline_wrist_outside=baseline[wall]["wrist"]["outside"]["counts"],
                          retained_elbow_outside=baseline[wall]["elbow"]["outside"]["counts"])
    for history, qs in paths.items():
        for tick,q in enumerate(qs):
            boxes,_ = hub.geometry.boxes(arm,q,names)
            c, axes, half = boxes["forearm"]
            origin = c + axes[:,0]*half[0]
            for wall, pieces in solids.items():
                for part, (x0,x1,y0,y1) in pieces.items():
                    center = origin + axes @ (np.array([x0+x1,y0+y1,0.])/2000)
                    shape = center,axes,np.array([x1-x0,y1-y0,hub.bridge.RIB_WIDTH_MM])/2000
                    status, gap, _ = hub.classify(shape,boxes[wrist])
                    stats = rows[wall]["parts"].setdefault(part,dict(counts=Counter(), minimum=None))
                    stats["counts"][status] += 1
                    if stats["minimum"] is None or gap < stats["minimum"]["guarded_axis_margin_m"]:
                        stats["minimum"] = dict(history=history,tick=tick,guarded_axis_margin_m=gap,status=status)
    for row in rows.values():
        row["passes_sampled_external_and_mass"] = (row["residual_mass_g"] >= 0
            and set(row["retained_elbow_outside"]) == {"separated"}
            and set(row["parts"]["outer"]["counts"]) == {"separated"})
    return rows


def study():
    prior = hub.prior
    source = prior.fb.dynamics.load(*SOURCE)
    bridge = prior.fb.dynamics.load(*hub.SOURCE)
    paths = prior.paths()
    if (source["source_sha256"] != hub.SOURCE[1] or source["pose_sha256"] !=
            {n:prior.fb.bc._digest(qs) for n,qs in paths.items()}):
        raise ValueError("Source mismatch")
    original = prior.grid.beam.replay.access.loaded.model.source.matched.inputs()[-2]
    by_key = {(r["design_sha256"],tuple(r["channel_mm"])):r for r in bridge["rows"]}
    rows = []
    for old in source["rows"]:
        candidate = by_key.pop((old["design_sha256"],tuple(old["channel_mm"])))
        result = None
        if old["results"] is not None:
            arm = prior.grid.beam.replay.structural.beam.section_arm(original,old["dimensions_mm"])
            if prior.fb.bc._digest(arm.model_dump(mode="json")) != candidate["design_sha256"]:
                raise ValueError("Candidate geometry mismatch")
            result = replay(arm,paths,candidate["cases"],bridge["density_kg_m3"],old["results"])
        rows.append(dict(dimensions_mm=old["dimensions_mm"],channel_mm=old["channel_mm"],
            design_sha256=old["design_sha256"],prior_failed=old["prior_failed"],
            previous_mass_failures=old["mass_failures"], cases=result))
    if by_key:
        raise ValueError("Missing archived design")
    return prior.fb.bc.seal(dict(schema="daedalus.bc_detour_stepped_rib.v1",source_sha256=SOURCE[1],
        bridge_sha256=hub.SOURCE[1],pose_sha256=source["pose_sha256"], proximal_shift_mm=SHIFT_MM,
        connector_y_bounds_mm=[CONNECTOR_BOTTOM_MM,CONNECTOR_TOP_MM], sample_hz=48, rows=rows,
        scope="One-piece gross solid with 3 x 12 mm legs and shared 36 mm² faces on a finite interior connector. "
        "The shifted foot seats on the existing 12.1 mm wrist insert. Retain elbow diagnostics and prior hardware. "
        "Only the outer wrist leg lies beyond the assumed 20 mm hub cube. Inside overlap does not establish "
        "a bearing or usable attachment. Tube-wall endpoints and nominal at archived poses only. No verification "
        "of strength, cutouts, actual hub, fastener geometry, running tolerances or continuous motion."))


if __name__ == "__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
