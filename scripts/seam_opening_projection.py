"""Estimate visible gap coverage from two projected edges before mesh intersection."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from scripts.replay_seam_bundle import samples
from scripts.seam_positive_screen import NODE, ROOT, VIEWS, checked, decode, encode, load_bundle, offsets

MID = "ab772889233166ac9ae1014b82d381804c93c62534c6d460e83324871764b5e8"


def opening_peak(edges, rays):
    """Count rays between corresponding finite segments in the zero-edge frame."""
    (a,b),(c,d) = edges
    u = b-a
    length = np.linalg.norm(u)
    if not length:
        raise ValueError("Collapsed baseline")
    u = u/length
    n = np.array([-u[1],u[0]])
    x = (rays-a) @ u
    y = (rays-a) @ n
    span = (d-c) @ u
    if span <= 0:
        raise ValueError("Reversed or collapsed correspondence")
    t = (x-(c-a) @ u)/span
    height = (c-a) @ n + t*((d-c) @ n)
    inside = (x>=0) & (x<=length) & (t>=0) & (t<=1) & (y*height>0) & (abs(y)<abs(height))
    return float(inside.mean(axis=1).max())


def study(directory):
    mid = json.loads(checked(ROOT / "workcell-seam-intermediate-offsets-v1.json", MID))
    prior = json.loads(checked(ROOT / "workcell-seam-new-views-v1.json", VIEWS))
    nodes = json.loads(checked(ROOT / "workcell-seam-node-transfer-v1.json", NODE))
    spec, meshes = load_bundle(directory)
    views = {v["view_id"]:v for v in spec["views"]}
    rotation = np.array(nodes["cases"][0]["matrix"])[:3,:3]
    threshold = spec["minimum_change"]
    cases = []
    for label, source in (("intermediate",mid),("outer",prior)):
        rows, world = [], {}
        for r in source["results"]:
            base = views[r["base"]]
            distance = r["distance_m"]
            matrix = np.eye(4)
            matrix[:3,:3] = rotation
            matrix[:3,3] = [distance,distance,-distance]
            x,z = base["camera_center_xz_m"]
            local = np.array([x+prior["shift_x_m"],base["plane_y_m"],z])
            origin = rotation @ local + matrix[:3,3]
            edges = []
            for i,kind in ((0,"zero"),(2,"positive")):
                name = base["cases"][i]["file"]
                ident = f"{distance}/{name}" if label=="intermediate" else f"{distance}/{base['face']}/{kind}"
                if ident not in world:
                    mesh = meshes[name]
                    blob = encode(mesh,matrix)
                    if sha256(blob).hexdigest()!=source["files"][ident]:
                        raise ValueError("Changed frame control")
                    vertices,_ = decode(blob,mesh,matrix)
                    world[ident] = vertices[mesh.faces[0,:2]]
                edges.append((offsets(world[ident],origin)[r["mode"]] @ rotation + local)[:,[0,2]])
            view = dict(base, roll_deg=r["roll_deg"], camera_center_xz_m=local[[0,2]])
            predicted = opening_peak(edges,samples(spec,view))
            observed = r["peak"] if label=="intermediate" else r["positive_peak"]
            valid = r["status"] != "invalid_depth"
            rows.append(dict(base=r["base"],distance_m=distance,mode=r["mode"],roll_deg=r["roll_deg"],
                             predicted=predicted, observed=observed if valid else None,
                             agrees=(predicted>=threshold)==(observed>=threshold) if valid else None))
        valid = [r for r in rows if r["observed"] is not None]
        cases.append(dict(group=label, valid=len(valid), excluded=len(rows)-len(valid),
                          disagreements=sum(not r["agrees"] for r in valid),
                          max_error=max(abs(r["predicted"]-r["observed"]) for r in valid),results=rows))
    return dict(schema="daedalus.seam_opening_projection.v1", intermediate_sha256=MID,outer_sha256=VIEWS,
                node_sha256=NODE,threshold=threshold,cases=cases)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory",type=Path)
    print(json.dumps(study(parser.parse_args().directory),indent=2,sort_keys=True,allow_nan=False))
