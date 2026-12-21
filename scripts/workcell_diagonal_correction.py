"""Bound the smallest inward radial command that clears a displaced bushing."""
import json
import math

import numpy as np

from scripts.workcell_bore_contacts import planes
from scripts.workcell_diagonal_entry import ROOT, DIRECTIONS, approach, bounds, load, read

ENTRY = "d809fc32a5d53f6fee6178a8646dbf291a562d8314266d23aab8b203d9294069"
STEP_UM = .01


def radial_limit(offset, normals, support, radius):
    """Solve each facet inequality on the segment from the original axis to the centre."""
    allowance = support - radius
    if not np.isfinite(allowance).all() or np.any(allowance <= 0):
        raise ValueError("Centred pin lacks positive clearance")
    projections = normals @ offset
    if np.all(projections < allowance):
        return 0.
    active = projections >= allowance
    return float(np.linalg.norm(offset) * np.max(1 - allowance[active] / projections[active]))


def placements(parent):
    source = load(read("complex-workcell-001.glb", parent["source_sha256"]))
    shared = load(read("workcell-reuse-001.glb", parent["shared_sha256"]))
    for case in parent["rows"]:
        node = case["node"]
        pose, key = shared.graph[node]
        target = pose.copy()
        direction = np.asarray(DIRECTIONS[case["direction"]])
        target[[0, 2], 3] += direction * case["signed_distance_um"] * 1e-6 / np.linalg.norm(direction)
        mesh = shared.geometry[key].copy().apply_transform(target)
        center, normals, support = planes(mesh)
        offset = bounds(source, node).mean(axis=0)[[0, 2]] - center
        radius = parent["diameter_mm"] / 2000
        yield case, mesh, offset, normals, support, radius


def study():
    parent = json.loads(read("workcell-diagonal-entry-v1.json", ENTRY))
    rows = []
    for case, mesh, offset, normals, support, radius in placements(parent):
        limit = radial_limit(offset, normals, support, radius) * 1e6
        blocked = case["first_contact_mm"] is not None
        steps = math.floor(limit / STEP_UM) + 1 if blocked else 0

        def sweep(n):
            return approach(mesh, offset * (1 - n * STEP_UM * 1e-6 / np.linalg.norm(offset)))

        before = sweep(steps - 1) if steps else None
        after = sweep(steps)
        if after is not None or (steps and before is None):
            raise ValueError("Full insertion disagrees with facet prediction")
        rows.append(dict(node=case["node"], direction=case["direction"], signed_distance_um=case["signed_distance_um"],
                         gap_um=case["gap_um"], boundary_um=limit, first_clear_um=steps * STEP_UM,
                         previous_contact_mm=before, excess_over_penetration_um=limit-max(0., -case["gap_um"])))
    return dict(schema="daedalus.workcell_diagonal_correction.v1", parent_sha256=ENTRY,
                step_um=STEP_UM, diameter_mm=parent["diameter_mm"], rows=rows,
                scope="Local rigid insertion. Radial commands toward the translated centre. Tangency counts as contact.")


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, allow_nan=False))
