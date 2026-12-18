"""Compare job 400 and 415 bushing coverage without any background triangles."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.check_workcell_barrel_pixel import TARGET, grids, probes
from scripts.check_workcell_contour import meshes


def depth_stats(depths):
    """Pair identical rays before computing absolute errors in micrometres."""
    mask = np.logical_and.reduce([np.isfinite(depths[k]) for k in ("source","workcell","isolated")])
    result = {"common":int(mask.sum()), "total":int(mask.size)}
    for label in ("workcell","isolated"):
        error = np.abs(depths[label][mask]-depths["source"][mask])*1e6
        result[label] = (dict(median_um=round(float(np.median(error)),3),
                              max_um=round(float(error.max()),3),
                              above_100_um=int((error>100).sum())) if error.size else None)
    return result


def compare(data, archive=None, *, depth=False):
    if depth and archive is None:
        raise ValueError("Common depth needs both archived exports")
    raw = (data/"workcell-web-400-barrel-pixel.json").read_bytes()
    plan = json.loads(raw)
    if plan["elevation_deg"] != 30:
        raise ValueError("Expected the original elevation")
    context = json.loads((data/"bushing-web-415-context.json").read_text())
    models = dict(meshes(data, archive))
    cuts = trimesh.intersections.mesh_plane(models["source"], [0,1,0], [0,.770,0])[:, :, [0,2]]
    rows = []
    for i, ref in enumerate(plan["workcell.glb"]["rows"]):
        angle, side = ref["angle"], ref["side"]
        point = list(probes(cuts, angle, plan["inset_um"]))[int(side=="right")]
        row = dict(angle=angle, side=side)
        planes = {}
        for label, mesh in models.items():
            hits = []
            for n, plane, _ in grids([(TARGET,mesh.triangles)],point,angle,plan["pitch_um"]*1e-6):
                hits.append(int(np.isfinite(plane).sum()))
                if depth:
                    planes.setdefault(n,{})[label] = plane
            if label in ("source","workcell"):
                key = "workcell.glb" if label=="source" else "decoded.glb"
                scene = plan[key]["rows"][i]
                if (angle,side)!=(scene["angle"],scene["side"]) or hits!=[
                    sample["counts"].get(TARGET,0) for sample in scene["samples"]
                ]:
                    raise ValueError("Component coverage differs from visible coverage")
            if not depth:
                row[label] = hits
        if depth:
            row["depth"] = [depth_stats(v) for v in planes.values()]
        rows.append(row)
    return dict(plan_sha256=hashlib.sha256(raw).hexdigest(),
                sha256={k:context[k]["sha256"] for k in models},
                grid_sizes=[s["n"] for s in plan["workcell.glb"]["rows"][0]["samples"]], rows=rows)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive",type=Path)
    parser.add_argument("--depth",action="store_true")
    args = parser.parse_args()
    if args.depth and not args.archive:
        parser.error("--depth requires --archive")
    print(json.dumps(compare(Path("docs/physical_ai"),args.archive,depth=args.depth),indent=2,allow_nan=False))
