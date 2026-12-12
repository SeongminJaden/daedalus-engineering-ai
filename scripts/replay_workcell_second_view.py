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


def replay(geometry, evidence):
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
        for angle in (0, 2, 5):
            if name == "workcell.glb":
                refs = [sample_spokes(parts, 8+angle, radii/1000, x) for x in centers]
                templates[angle] = np.array([np.roll(ref, -k, axis=0) for ref in refs for k in range(4)])
            clean = sample_spokes(parts, 98+angle, radii/1000, centers[1])
            for width in (20, 80):
                covered = covered_rays(angle, radii, width)
                scores = ((clean | covered) != templates[angle]).sum(axis=(1, 2))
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
    return dict(job=400, mesh_sha256=prior["mesh_sha256"], true_tray=1, initial_heading_deg=98,
                candidate_index="4 * tray + initial heading index in (8,98,188,278)", rows=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("geometry", "evidence"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    print(json.dumps(replay(args.geometry, args.evidence), indent=2))
