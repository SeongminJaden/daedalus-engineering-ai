"""Replay the material walls of paired U inserts against adjacent stock boxes."""
from collections import Counter
import json

import numpy as np

from . import embodiment_behavior_clone_detour_adapter_pair as pair

prior = pair.budget.prior
SOURCE = ("embodiment-behavior-clone-detour-adapter-pair-v1.json",
          "f79ccde4cc784dcc31aa2e36a9bb2b4db64bc91f1a6d13f0033b1e790b71a7bb")
geometry = prior.clearance.support.prev


def components(stock, bore_height_mm, profile_mm, length_mm, end):
    center, axes, half = stock
    w, h, t = np.asarray(profile_mm) / 1000
    length = length_mm / 1000
    x = (-1 if end == "elbow" else 1) * (half[0] - length / 2)
    bottom = -bore_height_mm / 2000
    for name, y, z, height, width in (
        ("web", bottom + t/2, 0, t, w),
        ("negative_z_side", bottom + (t+h)/2, -(w-t)/2, h-t, t),
        ("positive_z_side", bottom + (t+h)/2, (w-t)/2, h-t, t),
    ):
        yield name, (center + axes @ [x, y, z], axes, np.array([length, height, width])/2)


def replay(samples, profile):
    by_wall = {}
    for case, spec in profile["cases"].items():
        by_end = {}
        for i, end in enumerate(("elbow", "wrist")):
            counts = Counter()
            walls = {}
            for history, tick, stock, neighbors in samples:
                statuses = []
                for wall, solid in components(stock, spec["bore_mm"][1], profile["channel_width_height_wall_mm"],
                                              profile["elbow_wrist_lengths_mm"][i], end):
                    sat = geometry.box_projection_margin(*solid, *neighbors[i])
                    status = sat["status"]
                    gap = sat["projection_margin_m"] - sat["roundoff_guard_m"]
                    row = walls.setdefault(wall, dict(counts=Counter(), minimum=None))
                    row["counts"][status] += 1
                    if row["minimum"] is None or gap < row["minimum"]["guarded_axis_margin_m"]:
                        row["minimum"] = dict(history=history, tick=tick, status=status, guarded_axis_margin_m=gap)
                    statuses.append(status)
                overall = ("envelope_overlap" if "envelope_overlap" in statuses else
                           "contact_or_unresolved" if "contact_or_unresolved" in statuses else "separated")
                counts[overall] += 1
            by_end[end] = dict(pose_counts=counts, components=walls)
        by_wall[case] = by_end
    return by_wall


def study():
    source = prior.fb.dynamics.load(*SOURCE)
    setback = prior.fb.dynamics.load(*pair.budget.SETBACK)
    if source["setback_source_sha256"] != pair.budget.SETBACK[1]:
        raise ValueError("Unexpected setback archive")
    paths = prior.paths()
    if {k: prior.fb.bc._digest(v) for k, v in paths.items()} != setback["pose_sha256"]:
        raise ValueError("Frozen trajectories differ")
    original = prior.grid.beam.replay.access.loaded.model.source.matched.inputs()[-2]
    rows = []
    for design in source["candidates"]:
        arm = prior.grid.beam.replay.structural.beam.section_arm(original, design["dimensions_mm"])
        if prior.fb.bc._digest(arm.model_dump(mode="json")) != design["design_sha256"]:
            raise ValueError("Candidate geometry differs")
        names = [j.child for j in arm.ordered_joints()]
        idx = names.index("forearm")
        samples = []
        for history, qs in paths.items():
            for tick, q in enumerate(qs):
                boxes, _ = geometry.boxes(arm, q, names)
                samples.append((history, tick, boxes["forearm"], (boxes[names[idx-1]], boxes[names[idx+1]])))
        for profile in design["profiles"]:
            rows.append(dict(dimensions_mm=design["dimensions_mm"], design_sha256=design["design_sha256"],
                channel_mm=profile["channel_width_height_wall_mm"],
                prior_failed={k: v["failed"] for k,v in profile["cases"].items()},
                samples_by_case=replay(samples, profile) if profile["passes_all"] else None))
    return prior.fb.bc.seal(dict(schema="daedalus.bc_detour_insert_clearance.v1", source_sha256=SOURCE[1],
        pose_sha256=setback["pose_sha256"], sample_hz=48, rows=rows,
        scope="Web lies on the local negative-Y inner flat, channel opens toward +Y, centered in Z. "
        "Nominal and both bounding tube-wall cases sampled separately. Each insert is three solids from original "
        "end plane into bore. Own adjacent full upper-arm or wrist-roll-body box only. Overlap counts use the guarded "
        "SAT status; contact or uncertain axes retained separately. Negative axis margins are not machining depths. "
        "No fastener solids, cutouts, joint geometry, alternate mounting flat, continuous sweep or physical fit qualification."))


if __name__ == "__main__":
    print(json.dumps(study(), sort_keys=True, indent=2, allow_nan=False))
