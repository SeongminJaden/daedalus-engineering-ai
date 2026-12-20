"""Compare exact edge collapse with paired reference-depth and image observations."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from scripts.seam_negative_control import NODE, ROOT, checked, decode, encode, load_bundle, offsets
from scripts.workcell_seam_normal import inward

VIEWS = "b576a08faa6d046eacd93951728e2f668b1803a708285943b3667c3c8eedc179"


def retained(zero, positive, normal):
    if zero.shape != (2,2) or positive.shape != (2,2) or not np.isfinite([zero,positive]).all():
        raise ValueError("Expected two finite projected endpoint pairs")
    return dict(collapsed=np.array_equal(zero,positive),
                signed_separation_um=((positive-zero) @ normal*1e6).tolist())


def study(directory):
    prior = json.loads(checked(ROOT / "workcell-seam-new-views-v1.json", VIEWS))
    nodes = json.loads(checked(ROOT / "workcell-seam-node-transfer-v1.json", NODE))
    spec, meshes = load_bundle(directory)
    if prior["node_sha256"] != NODE:
        raise ValueError("Frame evidence changed")
    matrices = {c["matrix"][0][3]:np.array(c["matrix"]) for c in nodes["cases"]}
    views = {v["view_id"]:v for v in spec["views"]}
    edges, measurements, rows = {}, {}, []
    for row in prior["results"]:
        distance, key, mode = row["distance_m"],row["base"],row["mode"]
        view = views[key]
        matrix = matrices[distance]
        rot, trans = matrix[:3,:3], matrix[:3,3]
        x,z = view["camera_center_xz_m"]
        origin = rot @ [x+prior["shift_x_m"],view["plane_y_m"],z] + trans
        pair = []
        for kind, index in (("zero",0),("positive",2)):
            file = view["cases"][index]["file"]
            mesh = meshes[file]
            ident = f"{distance}/{view['face']}/{kind}"
            if ident not in edges:
                blob = encode(mesh,matrix)
                if sha256(blob).hexdigest() != prior["files"][ident]:
                    raise ValueError("Unexpected node control")
                world,_ = decode(blob,mesh,matrix)
                edges[ident] = world[mesh.faces[0,:2]]
            pair.append((offsets(edges[ident],origin)[mode] @ rot)[:,[0,2]])
        normal = inward(meshes[view["cases"][0]["file"]].triangles[0])
        measurement = retained(*pair,normal)
        group = f"{distance}/{key}/{mode}"
        if measurements.setdefault(group,measurement) != measurement:
            raise ValueError("Roll changed endpoint geometry")
        lost = row["positive_missed"]
        if lost is None:
            verdict = "invalid_depth"
        elif measurement["collapsed"]:
            verdict = "hit" if lost else "extra"
        else:
            verdict = "miss" if lost else "clear"
        rows.append(dict(group=group, roll_deg=row["roll_deg"], verdict=verdict,
                         subdivision_flag=row["flag"], positive_peak=row["positive_peak"]))
    return dict(schema="daedalus.seam_positive_screen.v1", views_sha256=VIEWS, measurements=measurements,
                counts=dict(Counter(r["verdict"] for r in rows)), results=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    print(json.dumps(study(parser.parse_args().directory),indent=2,sort_keys=True,allow_nan=False))
