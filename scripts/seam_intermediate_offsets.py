"""Measure partial feature loss at intermediate translations using the paired GLB controls."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.seam_negative_control import PARENT, assess
from scripts.seam_positive_screen import NODE, ROOT, VIEWS, checked, decode, encode, inward, load_bundle, offsets, retained

SCREEN = "a05cf1a0b95012eb9e02788589e35394fa35389dbde9250b5a7a428f44db0d90"
DISTANCES = (12, 16, 24, 32, 48)


def study(directory):
    prior = json.loads(checked(ROOT / "workcell-seam-positive-screen-v1.json", SCREEN))
    views = json.loads(checked(ROOT / "workcell-seam-new-views-v1.json", VIEWS))
    nodes = json.loads(checked(ROOT / "workcell-seam-node-transfer-v1.json", NODE))
    poses = json.loads(checked(ROOT / "workcell-seam-foreground-v1.json", PARENT))
    if prior["views_sha256"] != VIEWS or views["node_sha256"] != NODE or views["reference_sha256"] != PARENT:
        raise ValueError("Unexpected control lineage")
    centers = {p["view"]:p["center_xz_m"] for p in poses["poses"]}
    rolls = sorted({r["roll_deg"] for r in views["results"]})
    matrix = np.array(nodes["cases"][0]["matrix"])
    rot = matrix[:3,:3]
    spec, meshes = load_bundle(directory)
    rows, files = [], {}
    for distance in DISTANCES:
        matrix[:3,3] = [distance,distance,-distance]
        worlds = {}
        for base in spec["views"]:
            key = base["view_id"]
            x,z = base["camera_center_xz_m"]
            local = np.array([x+views["shift_x_m"],base["plane_y_m"],z])
            origin = rot @ local + matrix[:3,3]
            names = [base["cases"][i]["file"] for i in (0,2)]
            normal = inward(meshes[names[0]].triangles[0])
            for name in names:
                if name not in worlds:
                    blob = encode(meshes[name],matrix)
                    files[f"{distance}/{name}"] = sha256(blob).hexdigest()
                    worlds[name],_ = decode(blob,meshes[name],matrix)
            for mode in ("relative_first","both_first"):
                pair = [trimesh.Trimesh(offsets(worlds[n],origin)[mode] @ rot + local,
                                        meshes[n].faces,process=False) for n in names]
                geometry = retained(*(m.triangles[0,:2][:,[0,2]] for m in pair),normal)
                for roll in rolls:
                    view = dict(base,roll_deg=roll,camera_center_xz_m=local[[0,2]])
                    (c0,zero),(c1,gap) = [assess(m,spec,view,centers[key]) for m in pair]
                    peak = float(abs(gap-zero).max())
                    if min(c0,c1) != 1:
                        status = "invalid_depth"
                    elif peak < spec["minimum_change"]:
                        status = "collapsed_miss" if geometry["collapsed"] else "distinct_miss"
                    else:
                        status = "detected"
                    rows.append(dict(distance_m=distance,base=key,mode=mode,roll_deg=roll,
                                     **geometry,peak=peak,status=status))
    return dict(schema="daedalus.seam_intermediate_offsets.v1", screen_sha256=SCREEN,
                files=files,counts=dict(Counter(r["status"] for r in rows)),results=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory",type=Path)
    print(json.dumps(study(parser.parse_args().directory),indent=2,sort_keys=True,allow_nan=False))
