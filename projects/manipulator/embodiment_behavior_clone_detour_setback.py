"""Smallest independent 0.1 mm end trims clearing neighboring stock on sampled poses."""
import json
import math

from . import embodiment_behavior_clone_detour_section_clearance as prior

SOURCE = ("embodiment-behavior-clone-detour-section-clearance-v1.json",
          "37acc00320cd74270efbe71799db71807cd1bbb175077b68880b9ddcffdb557e")
STEP_M = 0.0001
boxes = prior.clearance.support.prev


def trimmed(shape, left, right):
    center, axes, half = shape
    if min(left, right) < 0 or left + right >= 2 * half[0]:
        raise ValueError("Setbacks must leave positive tube length")
    h = half.copy()
    h[0] -= (left + right) / 2
    return center + axes[:, 0] * ((left - right) / 2), axes, h


def worst(samples, side, left, right, *, stop_on_failure=False):
    witness = None
    for case, tick, forearm, neighbors in samples:
        sat = boxes.box_projection_margin(*trimmed(forearm, left, right), *neighbors[side])
        gap = sat["projection_margin_m"] - sat["roundoff_guard_m"]
        if witness is None or gap < witness["guarded_projection_gap_m"]:
            witness = dict(case=case, tick=tick, guarded_projection_gap_m=gap, status=sat["status"])
        if stop_on_failure and gap <= 0:
            break
    return witness


def minimum(samples, side):
    def probe(index, quick):
        end = index * STEP_M
        return worst(samples, side, end if side == 0 else 0, end if side == 1 else 0,
                     stop_on_failure=quick)

    low, high = -1, math.ceil(2 * samples[0][2][2][0] / STEP_M) - 1
    if probe(high, True)["guarded_projection_gap_m"] <= 0:
        return dict(grid_steps=None, maximum_trim_witness=probe(high, False))
    while high - low > 1:
        mid = (high + low) // 2
        if probe(mid, True)["guarded_projection_gap_m"] > 0:
            high = mid
        else:
            low = mid
    return dict(grid_steps=high, trim_mm=high * STEP_M * 1000, passing=probe(high, False),
                previous=probe(low, False) if low >= 0 else None)


def design(arm, paths):
    names = [j.child for j in arm.ordered_joints()]
    idx = names.index("forearm")
    neighbors = [names[idx - 1], names[idx + 1]]
    samples = []
    for case, qs in paths.items():
        for tick, q in enumerate(qs):
            stock, _ = boxes.boxes(arm, q, names)
            samples.append((case, tick, stock["forearm"], [stock[n] for n in neighbors]))
    ends = [minimum(samples, side) for side in range(2)]
    length = arm.link("forearm").length_m
    combined = None
    if all(end["grid_steps"] is not None for end in ends):
        left, right = [end["grid_steps"] * STEP_M for end in ends]
        if left + right < length:
            combined = dict(remaining_length_mm=(length - left - right) * 1000,
                            elbow=worst(samples, 0, left, right), wrist=worst(samples, 1, left, right))
    return dict(sample_count=len(samples), neighbors=neighbors, elbow=ends[0], wrist=ends[1],
                combined=combined)


def study():
    data = prior.fb.dynamics.load(*SOURCE)
    paths = prior.paths()
    if {name: prior.fb.bc._digest(qs) for name, qs in paths.items()} != data["pose_sha256"]:
        raise ValueError("Pose histories differ")
    _, _, _, _, _, original, _ = prior.grid.beam.replay.access.loaded.model.source.matched.inputs()
    rows = [dict(outer_width_height_mm=[50, 70], result=design(original, paths))]
    for candidate in data["candidates"]:
        dims = candidate["dimensions_mm"]
        arm = prior.grid.beam.replay.structural.beam.section_arm(original, dims)
        if prior.fb.bc._digest(arm.model_dump(mode="json")) != candidate["design_sha256"]:
            raise ValueError("Section identity differs")
        rows.append(dict(dimensions_mm=dims, design_sha256=candidate["design_sha256"], result=design(arm, paths)))
    return prior.fb.bc.seal(dict(schema="daedalus.bc_detour_setback.v1", source_sha256=SOURCE[1],
        pose_sha256=data["pose_sha256"], grid_mm=STEP_M * 1000, sample_hz=48, designs=rows,
        assumptions="Trim each end of the local +X tube independently with the opposite end fixed. "
        "Require positive guarded SAT separation from its adjacent stock box over four archived pose histories. "
        "Replay both cuts together with unchanged joint frames. Values size full rectangular stock boxes on a discrete "
        "grid, without specified running clearance. Cut material changes attachment and load paths. No continuous sweep, "
        "hardware interfaces, cover, fasteners, tolerances, stiffness, strength, mass or redesigned dynamics verified."))


if __name__ == "__main__":
    print(json.dumps(study(), sort_keys=True, indent=2, allow_nan=False))
