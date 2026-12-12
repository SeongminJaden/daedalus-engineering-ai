"""Resolve quarter-turn camera hypotheses using overhead workcell depth rays."""
import argparse
import hashlib
import json
from itertools import combinations
from pathlib import Path

import numpy as np
import trimesh

from scripts.measure_roller_visibility import first_hits


def sample_spokes(parts, yaw_deg, radii, center_x=.87):
    theta = np.deg2rad(yaw_deg + 90*np.arange(4))[:, None]
    x = center_x + np.cos(theta)*radii
    z = -.62 + np.sin(theta)*radii
    height = np.full(x.shape, -np.inf)
    for mesh in parts:
        lo, hi = mesh.bounds
        mask = (lo[0] <= x) & (x <= hi[0]) & (lo[2] <= z) & (z <= hi[2])
        if hi[1] > .720 and mask.any():
            hits, _ = first_hits([("", mesh)], 1, 1, x[mask], z[mask])
            height[mask] = np.maximum(height[mask], hits)
    return height > .720


def partial_views(templates, observed, true_index):
    """Score every nonempty subset, keeping missing rays out of both scores."""
    errors = (observed != templates).sum(axis=2)
    rows = []
    for count in range(1, 5):
        for subset in combinations(range(4), count):
            score = errors[:, subset].sum(axis=1)
            winners = np.flatnonzero(score == score.min()).tolist()
            rows.append(dict(spokes=list(subset), true_errors=int(score[true_index]),
                             best_wrong_errors=int(np.delete(score, true_index).min()),
                             winners=winners))
    return rows


def replay(geometry, evidence, *, joint=False, missing=False):
    hashes = json.loads((evidence / "workcell-web-400-tray-yaw.json").read_text())["mesh_sha256"]
    radii = np.arange(5, 601, 5)
    joint = joint or missing
    centers = (.06, .33, .60, .87) if joint else (.87,)
    rows = []
    for name in ("workcell.glb", "decoded.glb"):
        path = geometry / name
        if hashlib.sha256(path.read_bytes()).hexdigest() != hashes[name]:
            raise ValueError("Unexpected workcell mesh")
        parts = trimesh.load_scene(path, process=False).dump()
        if name == "workcell.glb":
            references = [sample_spokes(parts, 8., radii/1000, x) for x in centers]
        if joint:
            templates = np.array([np.roll(ref, -k, axis=0) for ref in references for k in range(4)])
            for tray, center_x in enumerate(centers):
                observed = sample_spokes(parts, 98., radii/1000, center_x)
                if missing:
                    rows.append(dict(mesh=name, true_tray=tray,
                                     subsets=partial_views(templates, observed, 4*tray+1)))
                    continue
                for radius in (200, 400, 600):
                    differences = (observed != templates)[:, :, radii <= radius].sum(axis=(1, 2))
                    minimum = differences.min()
                    best = np.flatnonzero(differences == minimum)
                    other = np.delete(differences, 4*tray+1)
                    rows.append(dict(mesh=name, true_tray=tray, radius_mm=radius,
                                     true_errors=int(differences[4*tray+1]), best_wrong_errors=int(other.min()),
                                     winners=[[int(i//4), 8+90*int(i%4)] for i in best]))
            continue
        reference = references[0]
        observed = sample_spokes(parts, 98., radii/1000)
        for radius in (100, 200, 400, 600):
            keep = radii <= radius
            errors = [int(np.count_nonzero((observed != np.roll(reference, -k, axis=0))[:, keep]))
                      for k in range(4)]
            rows.append(dict(mesh=name, radius_mm=radius, rays=4*int(keep.sum()),
                             mismatch_counts=errors, best_yaws_deg=[8+90*k for k in range(4)
                                                                  if errors[k] == min(errors)]))
    if missing:
        return dict(job=400, mesh_sha256=hashes, radius_mm=600, pitch_mm=5, height_cutoff_m=.720,
                    true_yaw_deg=98, tray_centers_x_m=centers, camera_z_m=-.62,
                    spoke_offsets_deg=[0, 90, 180, 270], candidate_yaws_deg=[8, 98, 188, 278],
                    winner_index="4 * tray index + heading index", rows=rows)
    if joint:
        return dict(job=400, mesh_sha256=hashes, tray_centers_x_m=centers, camera_z_m=-.62,
                    true_yaw_deg=98, candidate_yaws_deg=[8, 98, 188, 278],
                    pitch_mm=5, height_cutoff_m=.720, rows=rows)
    return dict(job=400, mesh_sha256=hashes, camera_xz_m=[.87, -.62], true_yaw_deg=98,
                candidate_yaws_deg=[8, 98, 188, 278], pitch_mm=5, height_cutoff_m=.720, rows=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("geometry", type=Path)
    parser.add_argument("evidence", type=Path)
    parser.add_argument("--joint", action="store_true", help="Search all four tray centers and headings jointly")
    parser.add_argument("--missing-spokes", action="store_true", help="Score all 15 available-spoke subsets at 600 mm")
    args = parser.parse_args()
    print(json.dumps(replay(args.geometry, args.evidence, joint=args.joint, missing=args.missing_spokes), indent=2))
