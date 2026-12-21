"""Compare face labels, depth and bore-edge visibility on one shared placement."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from scripts.workcell_binding_audit import ROOT, bounds, load
from scripts.workcell_label_transfer import sample, sites

NODE = "bushing-0-1"
EDGE_MM = (-10.05, -9.95, 9.95, 10.05)


def rays(scene, center):
    patch = next(p for p in sites() if p[0] == NODE)
    face = sample(scene, points=[patch])
    edge = sample(scene, points=[(NODE, *center)], offsets=np.c_[EDGE_MM, np.zeros(4)] / 1000)
    return face, edge


def compare(reference, observed):
    result = {}
    for key, (ref, expected), (depth, names) in zip(("face", "edge"), reference, observed, strict=True):
        if not np.isfinite(ref).all():
            raise ValueError("Reference rays must have finite hits")
        seen = np.isfinite(depth)
        within = seen & (np.abs(depth - ref) <= .0005)
        result[key] = dict(rays=int(ref.size), matched_names=int((seen & (names == expected)).sum()),
                           matched_depth=int(within.sum()), missing_hits=int((~seen).sum()),
                           depth_failures=np.flatnonzero(~within).tolist(), owners=names.ravel().tolist(),
                           height_change_mm=[round(float(x), 6) if np.isfinite(x) else None
                                             for x in ((depth-ref)*1000).ravel()])
    return result


def study(candidate=None):
    parent = json.loads((ROOT / "workcell-binding-audit-v1.json").read_bytes())
    raw = (ROOT / "workcell-reuse-001.glb").read_bytes()
    if sha256(raw).hexdigest() != parent["identity"]["sha256"]:
        raise ValueError("Unexpected shared source")
    scene = load(raw)
    center = bounds(scene, NODE).mean(axis=0)[[0, 2]]
    reference = rays(scene, center)
    if not np.all(reference[0][1] == NODE) or (reference[1][1].ravel() == NODE).tolist() != [True, False, False, True]:
        raise ValueError("Unregistered face or edge rays")
    def measure(blob):
        return dict(sha256=sha256(blob).hexdigest(), **compare(reference, rays(load(blob), center)))
    rows = {"identity": measure(raw)}
    if candidate is not None:
        rows["candidate"] = measure(candidate)
        record = json.loads((ROOT / "workcell-web-400.json").read_bytes())["geometry"]
        if rows["candidate"]["sha256"] == record["export"]["sha256"]:
            original = (ROOT / "complex-workcell-001.glb").read_bytes()
            if sha256(original).hexdigest() != record["source"]["sha256"]:
                raise ValueError("Changed job 400 source")
            rows["job_400_input"] = measure(original)
            for group in ("face", "edge"):
                result = rows["job_400_input"][group]
                if result["matched_names"] != result["rays"] or result["matched_depth"] != result["rays"]:
                    raise ValueError("Different baseline observations")
            rows["job_400_output"] = rows.pop("candidate")
    else:
        for case in ("renamed", "removed_node", "shift_x_100um"):
            control = load(raw)
            pose, key = control.graph[NODE]
            if case == "shift_x_100um":
                shifted = pose.copy()
                shifted[0, 3] += .0001
                control.graph.update(frame_to=NODE, matrix=shifted, geometry=key)
            else:
                control.graph.transforms.remove_node(NODE)
                if case == "renamed":
                    control.graph.update(frame_to="renamed-bushing", matrix=pose, geometry=key)
            rows[case] = measure(control.export(file_type="glb", include_normals=False))
            if case in parent and rows[case]["sha256"] != parent[case]["sha256"]:
                raise ValueError("Binding control changed")
    return dict(schema="daedalus.workcell_binding_rays.v1", node=NODE, edge_x_mm=list(EDGE_MM),
                depth_limit_mm=.5, face_pitch_mm=1, cases=rows,
                scope="Orthographic overhead first hits in source coordinates. Exact names. No sensor noise.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate", type=Path)
    args = parser.parse_args()
    print(json.dumps(study(args.candidate.read_bytes() if args.candidate else None), indent=2, allow_nan=False))
