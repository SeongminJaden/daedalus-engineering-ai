"""Replay two registered quintic paths on the archived single-cable controls."""
import json
from pathlib import Path
import sys

import numpy as np
import trimesh

from scripts.workcell_cable_dwell import ISOLATED
from scripts.workcell_probe_refine import PARENT, refine, scan, trace

REFINED = "e0e81109c3e2669ba952fbb0c8db4a14c58048e5bc4faf2588b8674ce5ef6252"


def check_frame(tri, record):
    bounds = np.array([tri.min((0,1)),tri.max((0,1))])
    if len(tri)!=record["faces"] or not np.allclose(bounds,record["bounds_mm"],atol=1e-6,rtol=0):
        raise ValueError("Changed cable frame or triangle count")


def route(tick):
    nodes = scan.NODES if tick is None else np.delete(scan.NODES,tick)
    path = trace(nodes,scan.profile(nodes,30,scan.QUINTIC),2)
    return np.column_stack((path[:,0],783.6+path[:,1],np.full(len(path),85)))


def study(job617,job619):
    isolated = scan.archive("cable-web-619.json",ISOLATED)
    prior = scan.archive("workcell-web-400-probe-refine.json",REFINED)
    if prior["parent_sha256"] != PARENT:
        raise ValueError("Unexpected sweep")
    sweep = scan.archive("workcell-web-400-probe-slew.json",PARENT)
    error = np.array(sweep["xyz_error_mm"])
    source = scan.ROOT/"complex-workcell-001.glb"
    scan.scene(source,sweep["sha256"]["source"])
    model = trimesh.load_scene(source,process=False)
    pose,name = model.graph["cable-2"]
    original = model.geometry[name].copy().apply_transform(pose).triangles*1000
    cases = []
    for key,path in (("source",scan.ROOT/"cable-sweep-001.glb"),("job_617",job617),("job_619",job619)):
        tri = scan.scene(path,isolated[key]["sha256"])*1000
        check_frame(tri,isolated[key])
        if key=="source" and not np.array_equal(tri,original):
            raise ValueError("Isolated triangles differ from cable 2")
        for tick in (None,48):
            cases.append(dict(mesh=key,omitted_tick=tick,**refine(route(tick),tri,error,cap=.35)))
    return dict(schema="daedalus.probe_isolated.v1",isolated_sha256=ISOLATED,
                parent_sha256=REFINED,xyz_error_mm=error.tolist(),cases=cases,
                scope="Cable 2 in world coordinates. 30 mm quintic, 500 mm/s scan, 48 Hz, "
                "2 mm/s lift. No alignment adjustment. Clearance lower bound capped at 0.35 mm.")


if __name__ == "__main__":
    print(json.dumps(study(*map(Path,sys.argv[1:])),indent=2,allow_nan=False))
