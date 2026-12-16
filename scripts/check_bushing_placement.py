"""Compare identical bushing offsets in the two archived job 400 meshes."""
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.check_field_clearance import swept_peak
from scripts.check_field_travel import center
from scripts.check_scheduled_yaw import head_frame


def study(root, data):
    keys = ("launch-witness", "route-witness", "diagonal")
    raw = {k: (data/f"workcell-web-400-{k}.json").read_bytes() for k in keys}
    hashes = {k: hashlib.sha256(v).hexdigest() for k, v in raw.items()}
    launch, route, manifest = map(json.loads, raw.values())
    if any(launch["inputs"][k] != hashes[k] for k in keys[1:]):
        raise ValueError("Changed launch inputs")
    case = launch["cases"][0]
    a, b = np.array([center(270, 250), center(303.75, 1000)])*1000
    x, z = a + case["fraction"]*(b-a) + case["drift_um"]
    vertex = np.array(route["vertex_um"])
    radial = vertex - [x, vertex[1], z]
    normal = radial*np.sin(np.deg2rad(2))/np.linalg.norm(radial)
    normal[1] = np.cos(np.deg2rad(2))
    frame = head_frame(normal, case["yaw_deg"])
    origin = np.array([870000+x, 787880, -620000+z])
    offsets = [-50, -10, -1, -0.25, -0.2, 0, 0.2, 0.25, 1, 10, 50]
    rows = [dict(y_um=y) for y in offsets]
    counts = {}
    def gap(triangles):
        return float(-swept_peak(triangles, np.zeros(2), np.zeros(2), 4000))

    for name, digest in manifest["sha256"].items():
        path = root/name
        if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError("Changed mesh")
        scene = trimesh.load_scene(path, process=False).dump()
        moving, = [m for m in scene if m.metadata["name"] == launch["target"]]
        counts[name] = len(moving.faces)
        fixed = np.concatenate([m.triangles for m in scene if m is not moving])
        fixed_gap = gap((fixed*1e6-origin)@frame)
        local = (moving.triangles*1e6-origin)@frame
        for row in rows:
            row[name] = min(fixed_gap, gap(local + row["y_um"]*frame[1]))
            if row["y_um"] == 0 and abs(row[name]-case["normal_gap_um"][name]) > 1e-8:
                raise ValueError("Nominal gap changed")
    for row in rows:
        row["loss_um"] = row["workcell.glb"] - row["decoded.glb"]
    return dict(inputs=hashes, target=launch["target"], faces=counts,
                tracking_error_deg=case["tracking_error_deg"], rows=rows)


if __name__ == "__main__":
    print(json.dumps(study(Path("artifacts/beta/complex-workcell-001"), Path("docs/physical_ai")),
                     indent=2, allow_nan=False))
