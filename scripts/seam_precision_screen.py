"""Screen projected edge subdivision errors before evaluating pixel coverage."""
import json
import math

import numpy as np

from scripts.workcell_seam_normal import controls_for_edges
from scripts.seam_camera_relative import NODE, offsets
from scripts.seam_node_transfer import ROOT, PIN, checked

SPLITS = "1a12d6ce196fccd1f9860a88d0659b8e97f80eb3849a23d119d0433db316aade"


def screen(a, b, point, pitch, side, threshold):
    """Bound hits in an infinite strip containing the displaced edge triangle."""
    if (not np.isfinite([a,b,point]).all() or not math.isfinite(pitch) or pitch <= 0
            or not isinstance(side, int) or side < 1 or not 0 < threshold <= 1):
        raise ValueError("Invalid projected geometry or sampling grid")
    dx, dz = np.subtract(b, a)
    length = math.hypot(dx,dz)
    if length == 0:
        raise ValueError("Collapsed edge")
    width = abs(float(np.subtract(point,a) @ [-dz,dx])) / length
    # Along at least one grid axis the normal advances by pitch/(side*sqrt(2)) per subray.
    count = min(side, 1+math.floor(width*math.sqrt(2)*side/pitch))
    return dict(width_um=width*1e6, coverage_bound=count/side, flag=count/side >= threshold)


def projected_edge(view, r, edges, matrices, fraction):
    endpoints = edges[view["face"]]
    matrix = matrices[tuple(r["translation_m"])]
    rot, trans = matrix[:3,:3], matrix[:3,3]
    x,z = view["camera_center_xz_m"]
    local = np.array([x,view["plane_y_m"],z])
    points = np.vstack((endpoints, (1-fraction)*endpoints[0]+fraction*endpoints[1])).astype(np.float32).astype(float)
    delta = offsets(points @ rot.T + trans, rot @ local + trans)[r["mode"]]
    a,b,p = (delta @ rot + local)[:,[0,2]]
    return a,b,p


def study():
    prior = json.loads(checked(ROOT / "workcell-seam-split-edges-v1.json", SPLITS))
    nodes = json.loads(checked(ROOT / "workcell-seam-node-transfer-v1.json", NODE))
    spec = json.loads(checked(ROOT / "workcell-seam-diagnostics-v1.json", PIN))
    views = {v["view_id"]: v for v in spec["views"]}
    matrices = {tuple(np.array(c["matrix"])[:3,3]): np.array(c["matrix"]) for c in nodes["cases"]}
    edges = {face: mesh.triangles[0,:2] for _,face,mesh,_,_ in controls_for_edges()}
    rows = []
    for case in prior["cases"]:
        for r in case["results"]:
            view = views[r["view"]]
            a,b,p = projected_edge(view, r, edges, matrices, .5)
            if case["edge"] != 0:
                p = (a+b)/2
            result = screen(a,b,p,spec["pixel_pitch_m"],spec["subrays_per_side"],spec["minimum_change"])
            rows.append(dict(edge=case["edge"], view=r["view"], translation_m=r["translation_m"],
                             mode=r["mode"], **result, observed=r["status"]))
    valid = [r for r in rows if r["observed"] != "invalid_depth"]
    counts = dict(depth_invalid=len(rows)-len(valid), depth_valid=len(valid),
                  flagged=sum(r["flag"] for r in valid),
                  missed=sum(not r["flag"] and r["observed"]=="zero_alarm" for r in valid),
                  extra=sum(r["flag"] and r["observed"]!="zero_alarm" for r in valid))
    return dict(schema="daedalus.seam_precision_screen.v1", split_sha256=SPLITS, node_sha256=NODE,
                manifest_sha256=PIN, counts=counts, results=rows)


if __name__ == "__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
