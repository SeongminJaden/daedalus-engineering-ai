"""Transfer the four intact inspection sites to all job 400 bushings."""
import hashlib
import json
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import trimesh

from scripts.check_hinge_scan import spot_average
from scripts.measure_roller_visibility import first_hits


def read_spots(meshes, name, center, offsets, step):
    # Include the ±50 µm shift and 40 µm half spot around each fixed site.
    axis = np.arange(-90,90+step,step)
    grid = np.array([(x,z) for x in axis for z in axis])
    x,z = (center+(grid[:,None,:]+offsets)*1e-6).transpose(2,0,1)
    lo,hi = [x.min(),z.min()],[x.max(),z.max()]
    parts = []
    for label,mesh in meshes:
        bounds = mesh.bounds[:,[0,2]]
        if np.any(bounds[0]>hi) or np.any(bounds[1]<lo):
            continue
        tri = mesh.triangles
        uv = tri[:,:,[0,2]]
        keep = ((uv.min(axis=1)<=hi) & (uv.max(axis=1)>=lo)).all(axis=1)
        parts.append((label,SimpleNamespace(triangles=tri[keep])))
    depth,owners = first_hits(parts,1,1,x,z)
    if not (owners==name).all():
        raise ValueError(f"Unexpected first hit at {name}")
    field = ((depth-.787)*1000).reshape(len(axis),len(axis),len(offsets))
    averaged = spot_average(field,int(40/step))
    stride = int(5/step)
    return averaged[::stride,::stride].reshape(441,len(offsets))


def quarter_turns(scenes, name, axis, offsets, step, bound, limit):
    """Independent registration at each visit, with a shared total dropout budget."""
    local = np.array([.017005,-.001985])
    visits = []
    for _ in range(4):
        source,export = [read_spots(scene,name,axis+local,offsets,step) for scene in scenes]
        if (np.abs(source)+bound>limit).any():
            raise ValueError(f"Source outside height gate at {name}")
        visits.append(int((np.abs(export)-bound>limit).sum(axis=1).min()))
        local = local[::-1]*[-1,1]
        offsets = offsets[:,::-1]*[-1,1]
    return dict(name=name,minimum_outliers=visits,total=sum(visits))


def study(root, step=5, turns=False):
    prior = json.loads(Path("docs/physical_ai/hinge-web-413-flat.json").read_text())
    chosen = next(r for r in prior["rows"] if r["strip_width_um"]==450 and r["step_um"]==step)
    offsets = np.array(prior["offsets_um"])[chosen["indices"]]
    hashes,scenes = {},[]
    for filename in ("workcell.glb","decoded.glb"):
        path = root/filename
        hashes[filename] = hashlib.sha256(path.read_bytes()).hexdigest()
        if hashes[filename]!=prior["sha256"][filename]:
            raise ValueError("Changed workcell")
        scenes.append([(m.metadata["name"],m) for m in trimesh.load_scene(path,process=False).dump()])
    rows = []
    for tray,x in enumerate((.06,.33,.60,.87)):
        for j in range(9):
            name = f"bushing-{tray}-{j}"
            axis = np.array([x+(j%3-1)*.07,-.62-(j//3-1)*.07])
            if turns:
                rows.append(quarter_turns(scenes,name,axis,offsets,step,prior["depth_bound_mm"],chosen["height_gate_mm"]))
                continue
            center = axis+[.017005,-.001985]
            source,export = [read_spots(scene,name,center,offsets,step) for scene in scenes]
            bound = prior["depth_bound_mm"]
            limit = chosen["height_gate_mm"]
            passed = (np.abs(source)+bound<=limit).all(axis=1)
            outliers = (np.abs(export)-bound>limit).sum(axis=1)
            rows.append(dict(name=name,source_passes=int(passed.sum()),min_outliers=int(outliers.min()),
                             protected_pairs=[int(passed.sum())*int((outliers>k).sum()) for k in range(3)]))
    result = dict(sha256=hashes,step_um=step,offsets_um=offsets.tolist(),rows=rows)
    if turns:
        baseline = json.loads(Path("docs/physical_ai/workcell-web-400-flat-transfer.json").read_text())
        expected = {r["name"]:r["min_outliers"] for r in baseline["rows"]}
        if any(r["minimum_outliers"][0]!=expected[r["name"]] for r in rows):
            raise ValueError("First visit disagrees with archived probe")
        result.update(angles_deg=[0,90,180,270],depth_bound_mm=prior["depth_bound_mm"],
                      height_gate_mm=chosen["height_gate_mm"])
    return result


if __name__=="__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--step",type=float,choices=(2.5,5),default=5)
    parser.add_argument("--turns",action="store_true",help="Rotate the same four sites around each bushing")
    print(json.dumps(study(Path("artifacts/beta/complex-workcell-001"),**vars(parser.parse_args())),indent=2))
