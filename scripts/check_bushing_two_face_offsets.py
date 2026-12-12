"""Search entry offsets for the remaining midpoint failure on tray 3."""
import argparse
import hashlib
import json
import math
from pathlib import Path

import numpy as np

from scripts.compare_bushing_context import guided_margin_um
from scripts.measure_bushing_probe_tilt import bushings


def check(geometry, evidence, *, size_pin=False):
    ring_path = evidence / "workcell-web-400-ring-alignment.json"
    record = json.loads(ring_path.read_text())
    target = "bushing-3-4"
    meshes = []
    for filename in ("workcell.glb", "decoded.glb"):
        path = geometry / filename
        if hashlib.sha256(path.read_bytes()).hexdigest() != record["sha256"][filename]:
            raise ValueError("Expected frozen job 400 meshes")
        meshes.append(bushings(path)[target])
    sites = {r["name"]: r for r in record["bushings"]}
    pivot = np.array(sites[target]["pivot_m"])
    trials = []
    for i in range(9):
        reference = f"bushing-3-{i}"
        slope = np.array(sites[reference]["export"]["slope_xz"])
        face_allowance = 25 * math.sqrt(1 + np.dot(slope, slope))
        survivors = []
        best_margin = None
        screened = 0
        cover = []
        # Reference 1 had an unresolved positive upper bound on the 5 µm grid.
        step = 1 if i == 1 else 5
        half_diagonal = step / math.sqrt(2)
        for x in range(-55, 56, step):
            for z in range(-55, 56, step):
                shift = np.array([x, z])
                face_bound = max(math.hypot(*shift), math.hypot(*(shift + 41000 * slope))) + face_allowance
                # A feasible point lies within 55 µm of entry CAD even for
                # the inscribed 25 µm uncertainty disk. The nearest grid
                # center can be outside the feasible lens by half a cell diagonal.
                nominal_max = face_bound - face_allowance
                if nominal_max + 25 > 80 + half_diagonal:
                    continue
                origin = pivot + np.array([x, 0, z]) * 1e-6
                margins = [guided_margin_um(m, origin, slope, 9.630) for m in meshes]
                cover.append(min(margins) + half_diagonal)
                if face_bound > 80:
                    continue
                screened += 1
                if size_pin and (best_margin is None or min(margins) > best_margin["margin_um"]):
                    best_margin = dict(xz_um=[x, z], margin_um=min(margins), face_bound_um=face_bound)
                if min(margins) > 0:
                    survivors.append(dict(xz_um=[x, z], face_bound_um=face_bound,
                                          original_margin_um=margins[0], export_margin_um=margins[1],
                                          joint_slack_um=min(80-face_bound, *margins)))
        trials.append(dict(reference=reference, grid_spacing_um=step, within_face_bound=screened, passing=len(survivors),
                           relaxed_cells=len(cover), clearance_upper_um=max(cover, default=None),
                           best=max(survivors, key=lambda s: s["joint_slack_um"], default=None)))
        if size_pin:
            # Diameter changes by twice the radial margin; retain the +10 µm OD tolerance.
            lower = None if best_margin is None else 19.2 + 2 * best_margin["margin_um"] / 1000
            upper = None if not cover else 19.2 + 2 * max(cover) / 1000
            trials[-1]["nominal_contact_diameter_mm"] = dict(witness=best_margin, lower=lower, upper=upper)
    return dict(job=400, target=target, ring_sha256=hashlib.sha256(ring_path.read_bytes()).hexdigest(),
                depth_mm=41, datum_limit_um=80, position_error_um=25, max_od_mm=19.210,
                grid_extent_um=55, trials=trials)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("geometry", type=Path)
    parser.add_argument("evidence", type=Path)
    parser.add_argument("--size-pin", action="store_true", help="Bound the nominal first-contact diameter across entry offsets")
    args = parser.parse_args()
    print(json.dumps(check(args.geometry, args.evidence, size_pin=args.size_pin), indent=2, allow_nan=False))
