"""Validate the frozen two-stage screen on new camera rolls with the same synthetic meshes."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.replay_seam_bundle import samples
from scripts.seam_footprint_screen import occupancy, screen
from scripts.seam_negative_control import (NODE, PARENT, ROOT, assess, checked, decode, encode,
                                           load_bundle, offsets, subdivide)

SCREEN = "7f177da93a5b9283e45a6b0671fa185b1cda8f3d7c321cdff99a8e7766526569"
ROLLS = (13, 51, 109)


def study(directory):
    prior = json.loads(checked(ROOT / "workcell-seam-footprint-screen-v1.json", SCREEN))
    nodes = json.loads(checked(ROOT / "workcell-seam-node-transfer-v1.json", NODE))
    poses = json.loads(checked(ROOT / "workcell-seam-foreground-v1.json", PARENT))
    spec, meshes = load_bundle(directory)
    if prior["node_sha256"] != NODE or any(v["roll_deg"] in ROLLS for v in spec["views"]):
        raise ValueError("Expected unused camera rolls and frozen nodes")
    centers = {p["view"]:p["center_xz_m"] for p in poses["poses"]}
    rows, files = [], {}
    threshold = spec["minimum_change"]
    for case in nodes["cases"]:
        matrix = np.array(case["matrix"])
        rot, trans = matrix[:3,:3], matrix[:3,3]
        if trans[0] not in (8.,64.):
            continue
        for base in spec["views"]:
            zero, _, gap = (c["file"] for c in base["cases"])
            original = meshes[zero]
            x,z = base["camera_center_xz_m"]
            local = np.array([x+0.375e-6,base["plane_y_m"],z])
            views = [dict(base,roll_deg=roll,camera_center_xz_m=local[[0,2]]) for roll in ROLLS]
            groups = {}
            for kind, source in (("zero",original),("positive",meshes[gap]),("split",subdivide(original))):
                blob = encode(source, matrix)
                digest = sha256(blob).hexdigest()
                if kind != "split" and digest != case["files"][gap if kind=="positive" else zero]["sha256"]:
                    raise ValueError("Changed control")
                files[f"{trans[0]}/{base['face']}/{kind}"] = digest
                rounded = trimesh.Trimesh(source.vertices.astype(np.float32),source.faces,process=False)
                world, _ = decode(blob, rounded, matrix)
                for mode, delta in offsets(world, rot @ local + trans).items():
                    groups.setdefault(mode,{})[kind] = trimesh.Trimesh(delta @ rot + local,source.faces,process=False)
            for mode, group in groups.items():
                a,b = original.faces[0,:2]
                points = group["split"].vertices[[a,b,-1]][:,[0,2]]
                first = screen(*points,spec["pixel_pitch_m"],spec["subrays_per_side"],threshold)
                for view in views:
                    flag = first["flag"] and occupancy(points,samples(spec,view)) >= threshold
                    images = [assess(group[k],spec,view,centers[base["view_id"]]) for k in ("zero","positive","split")]
                    valid = all(c == 1. for c,_ in images)
                    ref, positive, split = (i for _,i in images)
                    peak = float(abs(split-ref).max())
                    signal = float(abs(positive-ref).max())
                    status = "invalid_depth"
                    if valid:
                        status = ("hit" if flag else "miss") if peak >= threshold else ("extra" if flag else "clear")
                    rows.append(dict(base=base["view_id"],roll_deg=view["roll_deg"], mode=mode, distance_m=float(trans[0]),
                                     strip_flag=first["flag"], flag=flag, status=status, peak=peak,
                                     positive_peak=signal, positive_missed=signal<threshold if valid else None))
    return dict(schema="daedalus.seam_new_views.v1", screen_sha256=SCREEN, reference_sha256=PARENT,
                node_sha256=NODE, shift_x_m=0.375e-6, files=files, counts=dict(Counter(r["status"] for r in rows)),
                results=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    print(json.dumps(study(parser.parse_args().directory),indent=2,sort_keys=True,allow_nan=False))
