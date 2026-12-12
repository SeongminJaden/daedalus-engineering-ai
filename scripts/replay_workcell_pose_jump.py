"""Test a displacement gate on a previously observed false tray assignment."""
import argparse
import hashlib
import json
import math
from pathlib import Path


def initialization_boundary(frame):
    # Synthetic camera pose used by localize_workcell_tray, in millimetres.
    dx, dz = frame["motion_xz_mm"]
    truth = (870 + dx, -620 + dz)
    positions = [(1000*x, 1000*z) for x, z in frame["camera_hypotheses_xz_m"]]
    target = positions[3]
    boundaries = []
    for other, rival in enumerate(positions[:3]):
        gap = math.dist(target, rival)
        normal = tuple((b-a)/gap for a, b in zip(target, rival))
        # Signed distance from ground truth to the equidistance line.
        radius = gap/2 - sum((p-a)*n for p, a, n in zip(truth, target, normal))
        boundaries.append((radius, other, normal))
    radius, rival, normal = min(boundaries)
    def select(offset):
        prior = tuple(p + offset*n for p, n in zip(truth, normal))
        return min(range(len(positions)), key=lambda i: math.dist(prior, positions[i]))
    return dict(motion_xz_mm=frame["motion_xz_mm"], tie_radius_mm=radius,
                competing_tray=rival, prior_error_direction_xz=normal,
                winner_1um_inside=select(radius-.001), winner_1um_outside=select(radius+.001))


def replay(directory, *, initialization=False):
    paths = [directory / f"workcell-web-400-tray-{key}.json" for key in ("localization", "foreground")]
    local, strips = [json.loads(p.read_text()) for p in paths]
    if local["mesh_sha256"] != strips["mesh_sha256"] or local["job"] != strips["job"]:
        raise ValueError("Expected matching mesh and job provenance")
    rows = []
    limit_mm = 20
    for mesh in local["mesh_sha256"]:
        frames = [row for row in local["rows"] if row["mesh"] == mesh]
        if [row["motion_xz_mm"] for row in frames] != [[0, 0], [7.3, -5.7], [-6.5, 4.1]]:
            raise ValueError("Expected the archived three-frame motion")
        strip = next(row for row in strips["rows"] if row["mesh"] == mesh and row["true_tray"] == 3)
        wrong = strip["shortest_wrong"]["assigned"]
        positions = [r["camera_hypotheses_xz_m"] for r in frames]

        def distance(frame_a, id_a, frame_b, id_b):
            return 1000 * math.dist(positions[frame_a][id_a], positions[frame_b][id_b])

        clean = [distance(i, 3, i+1, 3) for i in range(2)]
        jump = distance(0, 3, 1, wrong)
        recovery = distance(0, 3, 2, 3)
        alias = [distance(i, wrong, i+1, wrong) for i in range(2)]
        rows.append(dict(mesh=mesh, false_tray=wrong, strip_rays=strip["shortest_wrong"]["rays"],
                         clean_steps_mm=clean, corrupted_step_mm=jump,
                         recovery_from_last_accepted_mm=recovery, consistent_alias_steps_mm=alias,
                         clean_accepted=all(d <= limit_mm for d in clean),
                         corrupted_rejected=jump > limit_mm, recovery_accepted=recovery <= limit_mm,
                         consistent_alias_accepted=all(d <= limit_mm for d in alias)))
        if initialization:
            rows[-1]["absolute_initialization"] = [initialization_boundary(frame) for frame in frames]
    return dict(job=local["job"], gate_radius_mm=limit_mm,
                inputs={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}, rows=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--initialization", action="store_true", help="Bound independent XZ position error at startup")
    args = parser.parse_args()
    print(json.dumps(replay(args.directory, initialization=args.initialization), indent=2, allow_nan=False))
