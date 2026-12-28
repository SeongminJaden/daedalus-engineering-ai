"""Separate camera housing triangles from a named lens in WEB job 348."""
import hashlib
import io
import json
from pathlib import Path

import numpy as np
import trimesh


def classify(t, body):
    # Source radial envelope is 8 mm. Separate the distant rectangular corners.
    outside = np.linalg.norm(t[:, :, :2], axis=2) > 9
    if np.any(outside.any(axis=1) != outside.all(axis=1)):
        raise ValueError("Mixed radial triangle")
    plate = t[outside.all(axis=1)]
    rest = t[~outside.any(axis=1)]
    if len(plate):
        corners = {(x,y,body[0,2]) for x in body[:,0] for y in body[:,1]}
        a,b = (set(map(tuple, tri)) for tri in plate)
        common = sorted(a & b)
        if a | b != corners or len(common)!=2 or np.any(np.subtract(*common)[:2]==0):
            raise ValueError("No matching camera base rectangle")
    return dict(triangles=len(t), housing_triangles=len(plate),
                named_xy_mm=np.ptp(t.reshape(-1,3),axis=0)[:2].tolist(),
                remaining_xy_mm=np.ptp(rest.reshape(-1,3),axis=0)[:2].tolist())


def report():
    records = json.loads(Path("docs/physical_ai/inspection-stage-web-348.json").read_bytes())
    cases = {}
    for key, path in [("source","inspection-stage-001/inspection-stage.glb"),
                      ("returned","web_job_348/inspection-stage_glb.low.glb")]:
        blob = (Path("artifacts/beta")/path).read_bytes()
        digest = hashlib.sha256(blob).hexdigest()
        if digest != records["measurements"][key]["sha256"]:
            raise ValueError("Unexpected inspection stage")
        scene = trimesh.load_scene(io.BytesIO(blob), file_type="glb", process=False)
        def world(name):
            pose, geom = scene.graph[name]
            return scene.geometry[geom].copy().apply_transform(pose)
        cases[key] = dict(sha256=digest, **classify(world("lens").triangles*1000,
                                                    world("camera-body").bounds*1000))
    return cases


if __name__ == "__main__":
    print(json.dumps(report(), indent=2, allow_nan=False))
