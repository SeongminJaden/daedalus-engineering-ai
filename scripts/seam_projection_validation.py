"""Compare frozen opening predictions with mesh intersections in unseen rigid frames."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts import seam_opening_projection as model
from scripts.seam_negative_control import PARENT, assess

ROOT = model.ROOT
MODEL = "ee61a3d3d8bcf55c5742e931f01d63de3e051cd6f9e93b3cfb249067b9594792"
PRIOR = "7b5bae2ff5953d8225f9d4561834e309865cc13e60a45084f77cd08397dc6c09"
FRAMES = ((17,17), (37,43), (71,79))
ROLLS = (31,76)


def study(directory):
    model.checked(Path(model.__file__), MODEL)
    old = json.loads(model.checked(ROOT / "workcell-seam-opening-projection-v1.json", PRIOR))
    poses = json.loads(model.checked(ROOT / "workcell-seam-foreground-v1.json", PARENT))
    centers = {p["view"]: p["center_xz_m"] for p in poses["poses"]}
    spec, meshes = model.load_bundle(directory)
    threshold = old["threshold"]
    if spec["minimum_change"] != threshold or any(r["distance_m"] in dict(FRAMES) or r["roll_deg"] in ROLLS
                                                  for c in old["cases"] for r in c["results"]):
        raise ValueError("Expected new frames and original threshold")
    files, rows = {}, []
    for distance, degrees in FRAMES:
        angle = np.deg2rad(degrees)
        c,s = np.cos(angle),np.sin(angle)
        rotation = np.array([[c,0,s],[0,1,0],[-s,0,c]])
        matrix = np.eye(4)
        matrix[:3,:3] = rotation
        matrix[:3,3] = [distance,distance,-distance]
        world = {}
        for base in spec["views"]:
            key = base["view_id"]
            x,z = base["camera_center_xz_m"]
            local = np.array([x,base["plane_y_m"],z])
            origin = rotation @ local + matrix[:3,3]
            names = [base["cases"][i]["file"] for i in (0,2)]
            for name in names:
                if name not in world:
                    blob = model.encode(meshes[name],matrix)
                    files[f"{distance}/{name}"] = sha256(blob).hexdigest()
                    world[name],_ = model.decode(blob,meshes[name],matrix)
            for mode in ("relative_first","vertices_first","both_first"):
                pair = [trimesh.Trimesh(model.offsets(world[n],origin)[mode] @ rotation + local,
                                        meshes[n].faces,process=False) for n in names]
                edges = [m.triangles[0,:2][:,[0,2]] for m in pair]
                for roll in ROLLS:
                    view = dict(base,roll_deg=roll)
                    prediction = model.opening_peak(edges,model.samples(spec,view))
                    (c0,zero),(c1,gap) = [assess(m,spec,view,centers[key]) for m in pair]
                    measured = float(abs(gap-zero).max()) if min(c0,c1)==1 else None
                    if measured is None:
                        status = "invalid_depth"
                    elif measured >= threshold:
                        status = "hit" if prediction>=threshold else "miss"
                    else:
                        status = "false_alarm" if prediction>=threshold else "correct_negative"
                    rows.append(dict(distance_m=distance, rotation_deg=degrees, roll_deg=roll, mode=mode,
                                     base=key, predicted=prediction, measured=measured, status=status))
    return dict(schema="daedalus.seam_projection_validation.v1",model_sha256=MODEL,prior_sha256=PRIOR,
                reference_sha256=PARENT,files=files,threshold=threshold,counts=dict(Counter(r["status"] for r in rows)),
                results=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory",type=Path)
    print(json.dumps(study(parser.parse_args().directory),indent=2,sort_keys=True,allow_nan=False))
