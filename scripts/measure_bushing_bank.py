"""Check a rigid nine-pin inspection head at nine lateral registrations per tray."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.measure_workcell_depth import face_clearance


def registration_bound(axes, local):
    """Bracket the best fourth-tray clearance on a continuous XZ square."""
    divisions = 20
    step_mm = 0.1 / divisions
    centers = (np.arange(divisions) + 0.5) * step_mm - 0.05
    def evaluate(x, z):
        offset = np.array([x, z]) / 1000
        margins = [face_clearance(mesh, axis + offset, .747, .790)["radius_mm"] - 9.6
                   for axis, mesh in zip(axes, local)]
        return min(margins), x, z, int(np.argmin(margins))

    cells = [evaluate(x, z) for x in centers for z in centers]
    best = max(cells)
    count = len(cells)
    # Distance to a fixed set is 1-Lipschitz, as is the minimum over pins.
    # Keep cells whose half-diagonal bound can still beat the best witness.
    for _ in range(5):
        promising = [(x, z) for gap, x, z, _ in cells if gap + step_mm / np.sqrt(2) >= best[0]]
        step_mm /= 2
        cells = [evaluate(x + dx, z + dz) for x, z in promising
                 for dx in (-step_mm / 2, step_mm / 2) for dz in (-step_mm / 2, step_mm / 2)]
        count += len(cells)
        if not cells:
            break
        best = max(best, max(cells))
    upper = max([best[0]] + [row[0] + step_mm / np.sqrt(2) for row in cells])
    return dict(search_half_width_mm=.05, initial_cells_per_axis=divisions, evaluated_poses=count,
                offset_xz_mm=list(best[1:3]), limiting_pin_in_tray=best[3],
                maximum_gap_bounds_mm=[best[0], upper])


def compare(directory, bound=False):
    reference = json.loads((Path(__file__).resolve().parents[1] / "docs/physical_ai"
                            / "workcell-web-400-axis-error.json").read_text())
    results = {}
    for key, filename in (("source", "workcell.glb"), ("export", "workcell_glb.low.glb")):
        path = directory / filename
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if digest != reference[key]["sha256"]:
            raise ValueError(f"Unexpected {key} GLB")
        triangles = trimesh.load_scene(path, process=False).to_mesh().triangles
        low = triangles.min(axis=1)[:, [0, 2]]
        high = triangles.max(axis=1)[:, [0, 2]]
        sites = reference[key]["sites"]
        trays = []
        for start in range(0, 36, 9):
            axes = np.array([site["axis_xz_m"] for site in sites[start:start + 9]])
            # Include the entire 20 mm search window for every shifted axis.
            local = [triangles[((low <= a + .021) & (high >= a - .021)).all(axis=1)]
                     for a in axes]
            if bound:
                if start == 27:
                    trays.append(dict(tray=3, **registration_bound(axes, local)))
                continue
            poses = []
            for dx in (0., -.05, .05):
                for dz in (0., -.05, .05):
                    offset = np.array([dx, dz]) / 1000
                    margins = [face_clearance(mesh, axis + offset, .747, .790)["radius_mm"] - 9.6
                               for axis, mesh in zip(axes, local)]
                    if dx == dz == 0:
                        expected = [s["nominal_contact_diameter_mm"] / 2 - 9.6
                                    for s in sites[start:start + 9]]
                        np.testing.assert_allclose(margins, expected, atol=1e-7, rtol=0)
                    poses.append(dict(offset_xz_mm=[dx, dz], minimum_gap_mm=min(margins),
                                      limiting_site=start + int(np.argmin(margins))))
            trays.append(dict(tray=start // 9, poses=poses))
        results[key] = dict(sha256=digest, trays=trays)
    return dict(job=400, pin_diameter_mm=19.2, slab_y_mm=[747, 790], **results)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--bound-fourth-tray", action="store_true")
    args = parser.parse_args()
    print(json.dumps(compare(args.directory, args.bound_fourth_tray), indent=2, allow_nan=False))
