"""Rotate the simulated camera while holding the foreground strip in world space."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.replay_workcell_yaw_context import sample_spokes


def covered_rays(offset_deg, radii_mm, width_mm):
    # Strip is on original spoke 1; express ray locations in that strip's frame.
    theta = np.deg2rad(offset_deg + 90*(np.arange(4)-1))[:, None]
    along = np.cos(theta)*radii_mm
    across = np.sin(theta)*radii_mm
    return (along >= 412.5) & (along <= 602.5) & (abs(across) <= width_mm/2)


def minimum_foreground_samples(templates, observed):
    """Shortest filled interval, in ray samples, for each compatible pose."""
    lengths = {}
    for index, template in enumerate(templates):
        if (template & ~observed).any():
            continue
        spoke, radial = np.nonzero(observed & ~template)
        if not spoke.size or (spoke[0] == spoke[-1] and
                              observed[spoke[0], radial[0]:radial[-1]+1].all()):
            lengths[index] = int(radial[-1]-radial[0]+1) if spoke.size else 0
    return lengths


def compatible_poses(templates, observed):
    return list(minimum_foreground_samples(templates, observed))


def replay(geometry, evidence, *, foreground_model=False, measure_span=False):
    prior = json.loads((evidence / "workcell-web-400-joint-tray-yaw.json").read_text())
    rows = []
    templates = {}
    radii = np.arange(5, 601, 5)
    centers = prior["tray_centers_x_m"]
    for name in ("workcell.glb", "decoded.glb"):
        path = geometry / name
        if hashlib.sha256(path.read_bytes()).hexdigest() != prior["mesh_sha256"][name]:
            raise ValueError("Expected archived workcell geometry")
        parts = trimesh.load_scene(path, process=False).dump()
        baseline = {}
        initial_poses = {}
        for angle in (0, 2, 5):
            if name == "workcell.glb":
                refs = [sample_spokes(parts, 8+angle, radii/1000, x) for x in centers]
                templates[angle] = np.array([np.roll(ref, -k, axis=0) for ref in refs for k in range(4)])
            clean = sample_spokes(parts, 98+angle, radii/1000, centers[1])
            for width in (20, 80):
                covered = covered_rays(angle, radii, width)
                observed = clean | covered
                scores = (observed != templates[angle]).sum(axis=(1, 2))
                if angle == 0:
                    if not (scores[9] == 0 and scores[5] == 38 and sum(scores == 0) == 1):
                        raise ValueError("First view failed to reproduce the archived alias")
                    # Both widths cover the same samples at the original yaw.
                    baseline[width] = scores.copy()
                joint = baseline[width] + scores
                rows.append(dict(mesh=name, rotation_deg=angle, strip_width_mm=width,
                                 covered_rays=int(covered.sum()), changed_rays=int((covered & ~clean).sum()),
                                 second_true_errors=int(scores[5]), second_alias_errors=int(scores[9]),
                                 second_winners=np.flatnonzero(scores == scores.min()).tolist(),
                                 joint_true_errors=int(joint[5]), joint_alias_errors=int(joint[9]),
                                 joint_winners=np.flatnonzero(joint == joint.min()).tolist()))
                if foreground_model or measure_span:
                    lengths = minimum_foreground_samples(templates[angle], observed)
                    poses = list(lengths)
                    if angle == 0:
                        initial_poses[width] = lengths
                    rows[-1].update(foreground_compatible=poses,
                                    joint_compatible=sorted(initial_poses[width].keys() & lengths.keys()))
                    if measure_span:
                        rows[-1]["required_samples_across_views"] = {
                            i:max(lengths[i], initial_poses[width][i]) for i in rows[-1]["joint_compatible"]}
    return dict(job=400, mesh_sha256=prior["mesh_sha256"], true_tray=1, initial_heading_deg=98,
                candidate_index="4 * tray + initial heading index in (8,98,188,278)", rows=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("geometry", "evidence"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--foreground-model", action="store_true",
                        help="Allow one unknown contiguous foreground interval per view")
    parser.add_argument("--measure-span", action="store_true",
                        help="Find the smallest per-view interval cap admitting each joint candidate")
    args = parser.parse_args()
    print(json.dumps(replay(args.geometry, args.evidence, foreground_model=args.foreground_model, measure_span=args.measure_span), indent=2))
