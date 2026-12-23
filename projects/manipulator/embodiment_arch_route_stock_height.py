"""Exact base-column/forearm hollow-stock gaps on frozen carried arch poses."""
import json
import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_arch_route_stock as baseline

SOURCE = ("embodiment-arch-route-stock-v1.json",
          "d2b9409a54ceca57695a9d013a46651449a2ef7bdcee123ec5ffc14e93505c93")
GRID_MM = (90., 60., 30., 120., 150., 180., 210., 240., 270.)
PAIR = ("base_column", "forearm")


def study():
    cad = baseline.cad
    fixed = baseline.local.base.fixed
    src = fixed.load(*SOURCE)
    traces = fixed.load(*baseline.SOURCE)
    kernel = cad.require_kernel()
    if kernel.name != "build123d":
        raise ValueError("Requires exact stock CAD kernel")
    arms = {}
    endpoints = []
    for route, row in zip(src["routes"],traces["rows"],strict=True):
        arm = fixed.bc._changed_forearm_length(fixed.bc.build_arm(),row["forearm_change_m"])
        arm.tool_offset_m += traces["extension_local_x_m"]
        sha = fixed.bc._digest(arm.model_dump(mode="json"))
        if sha != route["design_sha256"] or route["pair_id"] != row["pair_id"] or route["mode"] != row["mode"]:
            raise ValueError("Frozen route identity differs")
        arms[sha] = arm
        for site, old in enumerate(row["sites"]):
            hit = [s for s in route["states"] if s["site"] == site][-1]
            pose = src["poses"][hit["pose_id"]]
            if pose["q_rad"] != old["trial"]["updates"][-1]["q_after_rad"]:
                raise ValueError("Endpoint pose differs")
            endpoints.append(dict(pair_id=row["pair_id"],mode=row["mode"],site=site,pose_id=hit["pose_id"]))
    trials = {}

    def evaluate(height):
        variants = {}
        for sha, parent in arms.items():
            arm = parent.model_copy(deep=True)
            arm.link("base_column").genome.section.outer_height_m = height/1000
            solids = {}
            for name in PAIR:
                link = arm.link(name)
                s = link.genome.section
                solids[name] = cad.build_solid(link.length_m,s.outer_width_m,s.outer_height_m,s.wall_thickness_m,
                                                kernel,link_frame=True)
            variants[sha] = arm, solids
        poses = {}
        for handle, old in src["poses"].items():
            sha, q = old["design_sha256"], old["q_rad"]
            arm, solids = variants[sha]
            fk, original = (forward_kinematics(a,q) for a in (arm,arms[sha]))
            if not np.array_equal(fk.tool, original.tool) or any(not np.array_equal(fk.link_transforms[n],
                    original.link_transforms[n]) for n in fk.link_transforms):
                raise ValueError("Geometry change moved an archived frame")
            measured = cad.measure(*(cad._place(solids[n],fk.link_transforms[n],kernel) for n in PAIR))
            if height == 90.:
                expected, = (s for s in old["pairs"] if s["pair"] == list(PAIR))
                if any(measured[k] != expected[k] for k in measured):
                    raise ValueError("Nominal CAD differs")
            poses[handle] = measured
        trials[height] = dict(height_mm=height, poses=poses, design_sha256_by_parent={
            sha:fixed.bc._digest(arm.model_dump(mode="json")) for sha,(arm,_) in variants.items()},
            all_sampled_clear=all(s["status"] == "positive_gap" for s in poses.values()),
            all_endpoints_clear=all(poses[e["pose_id"]]["status"] == "positive_gap" for e in endpoints))
        return trials[height]["all_sampled_clear"]

    for height in GRID_MM:
        evaluate(height)
    brackets = []
    for direction in (-1,1):
        fail = 90.
        for candidate in sorted((h for h in GRID_MM if (h-90)*direction>0),key=lambda h:abs(h-90)):
            if not trials[candidate]["all_sampled_clear"]:
                fail = candidate
                continue
            passed = candidate
            for _ in range(6):
                mid = (fail+passed)/2
                if evaluate(mid):
                    passed = mid
                else:
                    fail = mid
            brackets.append(dict(direction=direction,failing_mm=fail,passing_mm=passed))
            break
    return dict(schema="daedalus.arch_route_stock_height.v1", stock_source_sha256=SOURCE[1],
                route_source_sha256=baseline.SOURCE[1],pair=list(PAIR),coarse_grid_mm=list(GRID_MM),
                endpoints=endpoints,trials=[trials[h] for h in sorted(trials)],brackets=brackets,
                scope="Exact hollow-stock common volume and distance for the selected pair at seeds and "
                      "joint-update endpoints. Positive gap above 1e-6 mm required for each sampled pose. "
                      "Finite height trials do not establish global minimality, swept clearance, other-pair "
                      "clearance, structural integrity, fabrication or hardware feasibility.")


if __name__ == "__main__":
    print(json.dumps(study(),indent=2,allow_nan=False))
