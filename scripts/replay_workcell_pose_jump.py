"""Test a displacement gate on a previously observed false tray assignment."""
import argparse
import hashlib
import json
import math
from pathlib import Path


def replay(directory):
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
    return dict(job=local["job"], gate_radius_mm=limit_mm,
                inputs={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}, rows=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    print(json.dumps(replay(parser.parse_args().directory), indent=2, allow_nan=False))
