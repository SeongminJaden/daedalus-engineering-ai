"""Adjacent stock checks for solid ribs inside and outside an illustrative hub."""
from collections import Counter
from itertools import product
import json

import numpy as np
from . import embodiment_behavior_clone_detour_bridge as bridge

prior = bridge.inserts.prior
geometry = bridge.inserts.geometry
SOURCE = ("embodiment-behavior-clone-detour-bridge-v1.json",
          "e50d7931699bd8b3dd4e7ff9735eb84041d3e139b5d507bb297f49bb1c3a45fd")
HUB_HALF_MM = 10.
INTERIOR_POINTS = np.array(list(product((-.8, 0., .8), repeat=3)))


def pieces(stock, end, span_mm):
    center, axes, half = stock
    origin = center + (1 if end == "wrist" else -1) * half[0] * axes[:, 0]
    if span_mm <= HUB_HALF_MM or max(bridge.RIB_AXIAL_MM, bridge.RIB_WIDTH_MM) >= 2*HUB_HALF_MM:
        raise ValueError("Rib must cross the hub bottom face only")
    for name, a, b in (("inside", 0., HUB_HALF_MM), ("outside", HUB_HALF_MM, span_mm)):
        yield name, (origin - axes[:,1] * ((a+b)/2000), axes,
                     np.array([bridge.RIB_AXIAL_MM, b-a, bridge.RIB_WIDTH_MM])/2000)


def classify(shape, neighbor):
    sat = geometry.box_projection_margin(*shape, *neighbor)
    # A strict shared interior point also proves positive overlap when near-parallel SAT axes are unresolved.
    c, r, h = shape
    d, s, k = neighbor
    points = c + (INTERIOR_POINTS*h) @ r.T
    depth = float(np.max(np.min(k - abs((points-d) @ s), axis=1)))
    status = "envelope_overlap" if depth > sat["roundoff_guard_m"] else sat["status"]
    return status, sat["projection_margin_m"] - sat["roundoff_guard_m"], depth


def replay(arm, paths, cases):
    names = [j.child for j in arm.ordered_joints()]
    idx = names.index("forearm")
    stats = {}
    for hist, qs in paths.items():
        for tick, q in enumerate(qs):
            stock, _ = geometry.boxes(arm, q, names)
            for wall, case in cases.items():
                for end, other in (("elbow", names[idx-1]), ("wrist", names[idx+1])):
                    for region, shape in pieces(stock["forearm"], end, case["rib_span_each_mm"]):
                        result = stats.setdefault(wall, {}).setdefault(end, {}).setdefault(region,
                            dict(counts=Counter(), minimum=None))
                        status, gap, depth = classify(shape, stock[other])
                        result["counts"][status] += 1
                        if result["minimum"] is None or gap < result["minimum"]["guarded_axis_margin_m"]:
                            result["minimum"] = dict(history=hist,tick=tick,status=status,guarded_axis_margin_m=gap,
                                max_test_point_neighbor_interior_margin_m=depth)
    return stats


def study():
    src = prior.fb.dynamics.load(*SOURCE)
    paths = prior.paths()
    if src["pose_sha256"] != {k:prior.fb.bc._digest(v) for k,v in paths.items()}:
        raise ValueError("Archived pose mismatch")
    original = prior.grid.beam.replay.access.loaded.model.source.matched.inputs()[-2]
    rows = []
    for candidate in src["rows"]:
        result = None
        if candidate["passes_all_mass_cases"]:
            arm = prior.grid.beam.replay.structural.beam.section_arm(original, candidate["dimensions_mm"])
            if prior.fb.bc._digest(arm.model_dump(mode="json")) != candidate["design_sha256"]:
                raise ValueError("Section geometry mismatch")
            result = replay(arm, paths, candidate["cases"])
        rows.append(dict(dimensions_mm=candidate["dimensions_mm"],channel_mm=candidate["channel_mm"],
            design_sha256=candidate["design_sha256"], source_passes_mass=candidate["passes_all_mass_cases"],
            prior_failed=candidate["previous_failed"], mass_failures=[k for k,v in (candidate["cases"] or {}).items()
            if not v["passes_mass"]], results=result))
    return prior.fb.bc.seal(dict(schema="daedalus.bc_detour_hub.v1", source_sha256=SOURCE[1],
        pose_sha256=src["pose_sha256"], hub_half_width_mm=HUB_HALF_MM, sample_hz=48, rows=rows,
        scope="A 20 mm cube centered at each joint origin, aligned to forearm axes, designates a possible engagement "
        "region. Split the finite rib at local Y=-10 mm; the two solids share their boundary face. Strict overlap "
        "with the outside piece proves stock intersection beyond the hub; boundary contact remains unresolved. "
        "Interior overlap is diagnostic only. Synthetic adjacent full boxes, nominal and two tube-wall endpoints, "
        "sampled poses only; no real hub, pin, cutout, bearing, fastener or physical load path verified."))


if __name__ == "__main__":
    print(json.dumps(study(), sort_keys=True, indent=2, allow_nan=False))
