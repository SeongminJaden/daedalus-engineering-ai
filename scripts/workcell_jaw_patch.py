"""Replace only two WEB jaw targets with measured source-layer support midpoints."""
import json

import numpy as np

from scripts.workcell_jaw_center import closure, verify_window
from scripts.workcell_jaw_grid import AXES, BOUND, CENTRES_M, choose, fixtures, lattice, load, read

PARENT = "686c1b3014ecd9f587e68905e6fe19dcf09f7905c65754cd3a76108a52779e8c"
LAYER = "875b7222641494d7b119adbd7e73ff3007b3c582e7563ffab9067c4d0018b617"


def contacts(scene, name):
    _, i, k = name.split("-")
    x, z = np.array(CENTRES_M[int(i)])*1000 + np.array([int(k)%3-1, 1-int(k)//3])*70
    pose, key = scene.graph[name]
    local = scene.geometry[key].copy().apply_transform(pose).triangles*1000-[x, 0, z]
    values = []
    for c, s in AXES:
        rotated = local@np.array([[c, 0, -s], [0, 1, 0], [s, 0, c]])
        if abs(rotated[:, :, 0]).max() >= 27.5:
            raise ValueError("Open jaw clearance lost")
        row = closure(rotated, depth=24)
        verify_window(rotated, row["midpoint_mm"])
        values.append(row["midpoint_mm"]*1000)
    return np.array(values)


def study():
    parent = json.loads(read("workcell-web-400-jaw-witnesses.json", PARENT))
    layer = load(read("workcell-bushing-collision-v1.glb", LAYER))
    replacement = {r["name"]:contacts(layer, r["name"]) for r in parent["minimum"]}
    origins = [r["origin_um"] for r in parent["common_origin_trials"]]
    grids = [(lattice(BOUND, o), lattice(20, o)) for o in origins]
    failures = {k:[] for k in ("source", "export", "patched")}
    comparisons = {}
    for name, key, target, _, _, normals, room in fixtures():
        if name in replacement:
            comparisons.setdefault(name, {})[key] = target.tolist()
            comparisons[name]["layer"] = replacement[name].tolist()
        for index, (jaws, pins) in enumerate(grids):
            gaps = (room-pins@normals.T).min(axis=1)
            def screen(midpoints):
                return choose(midpoints, gaps, 5, jaws=jaws, pins=pins)["status"]
            status = screen(target)
            if status != "pass":
                failures[key].append((name, index, status))
            if key == "export":
                patched = screen(replacement[name]) if name in replacement else status
                if patched != "pass":
                    failures["patched"].append((name, index, patched))
    summary = {}
    for mode, failed in failures.items():
        summary[mode] = dict(passes_by_origin=[36-sum(i == j for _, j, _ in failed) for i in range(len(origins))],
                             failed_sites={name:sorted({s for n, _, s in failed if n == name})
                                           for name in sorted({n for n, _, _ in failed})})
    return dict(schema="daedalus.jaw_patch.v1", parent_sha256=PARENT, layer_sha256=LAYER,
                targets_um=comparisons, origins_um=origins, screens=summary,
                scope="Offline substitution of four support midpoints per selected part. The visual "
                      "asset and source pin geometry remain fixed. Static geometric screen only.")


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, allow_nan=False))
