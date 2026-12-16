"""Transfer eleven fixed job 400 inspection pixels to every source bushing center."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.measure_roller_visibility import first_hits
from scripts.measure_workcell_pin_depth_map import local_parts


def study(root, data, mirror=False, rotate=False):
    keys = ("rim-section","rim-depth","diagonal")
    raw = {k:(data/f"workcell-web-400-{k}.json").read_bytes() for k in keys}
    hashes = {k:hashlib.sha256(v).hexdigest() for k,v in raw.items()}
    reference,depth,manifest = map(json.loads,raw.values())
    if any(reference["inputs"][k]!=hashes[k] for k in keys[1:]):
        raise ValueError("Changed section inputs")
    scenes = {}
    for name,digest in manifest["sha256"].items():
        path = root/name
        if hashlib.sha256(path.read_bytes()).hexdigest()!=digest:
            raise ValueError("Changed mesh")
        scenes[name] = trimesh.load_scene(path,process=False)
    centers = {m.metadata["name"]:np.round(m.bounds.mean(axis=0)[[0,2]],6)
               for m in scenes["workcell.glb"].dump() if m.metadata["name"].startswith("bushing-")}
    n,pitch = reference["n"],depth["pitch_um"]
    offsets = np.array([r["xz_um"] for r in reference["rows"]])
    transform = np.diag([1,-1 if mirror else 1])
    if rotate:
        transform = transform @ np.array([[0,1],[-1,0]])
    offsets = offsets @ transform
    step = pitch/n
    start = offsets.min(axis=0)-pitch/2
    end = offsets.max(axis=0)+pitch/2
    indices = (offsets-offsets.min(axis=0))/step
    if not np.array_equal(indices,indices.astype(int)):
        raise ValueError("Unaligned sampling lattice")
    grid = np.meshgrid(*(np.arange(a+step/2,b,step) for a,b in zip(start,end)))
    target = depth["target"]
    anchor = np.array(depth["vertex_m"])[[0,2]]-centers[target]
    anchor = anchor @ transform
    rows = []
    for site,center in sorted(centers.items()):
        origin = center+anchor
        x,z = (o+g*1e-6 for o,g in zip(origin,grid))
        heights = {}
        for name,scene in scenes.items():
            parts = local_parts(scene,origin+(start+end)*.5e-6,(end-start)*.5e-6)
            image,owner = first_hits(parts,1,1,x,z)
            if not np.all(owner==site):
                raise ValueError(f"Unexpected owner at {site}")
            values = [float(np.median(image[j:j+n,i:i+n])*1000) for i,j in indices.astype(int)]
            if site==target and not (mirror or rotate):
                control = [r["sections"][name]["median_mm"] for r in reference["rows"]]
                if not np.allclose(values,control,rtol=0,atol=1e-6):
                    raise ValueError("Reference medians changed")
            heights[name] = values
        rows.append(dict(site=site,source_center_xz_m=center.tolist(),median_mm=heights))
    return dict(inputs=hashes,reference=target,n=n,pitch_um=pitch,threshold_mm=reference["threshold_mm"],
                anchor_xz_m=anchor.tolist(),offsets_um=offsets.tolist(),rows=rows)


if __name__=="__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--mirror",action="store_true",help="Reflect the complete pattern across each source center in Z")
    parser.add_argument("--rotate",action="store_true",help="Rotate XZ to (-Z, X) after optional reflection")
    args = parser.parse_args()
    print(json.dumps(study(Path("artifacts/beta/complex-workcell-001"),Path("docs/physical_ai"),args.mirror,args.rotate),
                     indent=2,allow_nan=False))
