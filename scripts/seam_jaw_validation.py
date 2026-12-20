"""Test the frozen two-edge predictor on independently generated inspection jaws."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.seam_projection_validation import MODEL, ROOT, model
from scripts.replay_seam_bundle import PIN, foreground, samples

PRIOR = "be48e9909b651b58912fa3c2ad8ab65648850798d8be4478b5d3e6836f7f7818"


def fixture_blob(widths_um, backing_um, *, backing_z_m=0., slope=0.):
    parts = []
    edges = []
    for side in (-1,1):
        jaw = trimesh.creation.box(extents=(.008,.004,.012))
        jaw.apply_translation([side*.004,.002,0])
        ids = np.flatnonzero((jaw.vertices[:,0]==0) & (jaw.vertices[:,1]==0))
        if len(ids) != 2:
            raise ValueError("Expected a single front edge")
        ids = ids[np.argsort(jaw.vertices[ids,2])]
        edges.append(ids+sum(len(m.vertices) for m in parts))
        if side == 1:
            inner = jaw.vertices[:,0]==0
            jaw.vertices[inner,0] = np.interp(jaw.vertices[inner,2],[-.006,.006],widths_um)*1e-6
        parts.append(jaw)
    # A recessed backing strip can still occupy the foreground depth gate.
    plate = trimesh.creation.box(extents=(.0002,.001,.011))
    plate.apply_translation([0,.0005+backing_um*1e-6,backing_z_m])
    if slope:
        plate.vertices[:,0] *= .05
        plate.vertices[:,1] += slope*plate.vertices[:,0]
    parts.append(plate)
    mesh = trimesh.util.concatenate(parts)
    blob = mesh.export(file_type="glb",include_normals=False)
    return mesh, edges, blob


def fixture(widths_um, backing_um, *, backing_z_m=0., slope=0.):
    mesh, edges, blob = fixture_blob(widths_um, backing_um, backing_z_m=backing_z_m, slope=slope)
    saved = trimesh.load_mesh(BytesIO(blob),file_type="glb",process=False)
    if not np.array_equal(saved.vertices, mesh.vertices.astype(np.float32)) or not np.array_equal(saved.faces,mesh.faces):
        raise ValueError("Changed vertex correspondence")
    return saved, saved.vertices[np.array(edges)][:,:,[0,2]], sha256(blob).hexdigest()


def study():
    model.checked(Path(model.__file__),MODEL)
    prior = json.loads(model.checked(ROOT/"workcell-seam-projection-validation-v1.json",PRIOR))
    spec = json.loads(model.checked(ROOT/"workcell-seam-diagnostics-v1.json",PIN))
    threshold = prior["threshold"]
    views = [dict(camera_center_xz_m=[.37e-6,z],roll_deg=roll,
                  offsets_pixels=spec["views"][0]["offsets_pixels"]) for z in (-.003,0,.003) for roll in (9,37,68,112)]
    grids = np.stack([samples(spec,view) for view in views])
    cases = []
    for backing in (20.,.5):
        def render(mesh):
            return foreground(mesh,grids.reshape(-1,grids.shape[-2],2),0.,spec["near_depth_um"]*1e-6).reshape(len(views),-1)
        ref,_,digest = fixture([0,0],backing)
        baseline = render(ref)
        rows, files = [], {"reference":digest}
        for widths in ([1.,1.],[2.,2.],[.5,3.5],[3.5,.5]):
            mesh,edges,sha = fixture(widths,backing)
            files[str(widths)] = sha
            predictions = [model.opening_peak(edges,grid) for grid in grids]
            observed = abs(render(mesh)-baseline).max(axis=1)
            for view,pred,actual in zip(views,predictions,observed,strict=True):
                rows.append(dict(widths_um=widths,roll_deg=view["roll_deg"],center_xz_m=view["camera_center_xz_m"],
                                 predicted=pred,observed=float(actual)))
        cases.append(dict(backing_depth_um=backing,files=files,results=rows,
                          false_alarms=sum(r["predicted"]>=threshold>r["observed"] for r in rows),
                          misses=sum(r["predicted"]<threshold<=r["observed"] for r in rows),
                          largest_error=max(abs(r["predicted"]-r["observed"]) for r in rows)))
    return dict(schema="daedalus.seam_jaw_validation.v1",model_sha256=MODEL,prior_sha256=PRIOR,
                camera_sha256=PIN,threshold=threshold,cases=cases)


if __name__ == "__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
