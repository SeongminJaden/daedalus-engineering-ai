"""Finite axis-aligned backing in the orthographic jaw control."""
from pathlib import Path
import json
import numpy as np

from scripts.seam_jaw_validation import MODEL, PIN, ROOT, fixture, foreground, model, samples

PARENT = "9558f02911893030dcd9781b5287bee5e7b84b98ad074f301d1ac370d1b9d561"


def peak(edges, rays, bounds, gate):
    lo, hi = np.asarray(bounds)
    if not np.isfinite([*lo,*hi,gate]).all() or np.any(lo >= hi) or lo[1] < 0 or gate < 0:
        raise ValueError("Expected a finite recessed box and nonnegative depth gate")
    if lo[1] <= gate:
        covered = ((rays >= lo[[0,2]]) & (rays <= hi[[0,2]])).all(axis=-1)
        # The first endpoint has zero opening. Retain the full pixel denominator.
        rays = np.where(covered[...,None], edges[0,0], rays)
    return model.opening_peak(edges, rays)


def study():
    model.checked(Path(model.__file__), MODEL)
    prior = json.loads(model.checked(ROOT/"workcell-seam-jaw-validation-v1.json", PARENT))
    spec = json.loads(model.checked(ROOT/"workcell-seam-diagnostics-v1.json", PIN))
    gate = spec["near_depth_um"] * 1e-6
    views = prior["cases"][0]["results"][:12]
    grids = np.stack([samples(spec, dict(camera_center_xz_m=v["center_xz_m"],
                     roll_deg=v["roll_deg"], offsets_pixels=spec["views"][0]["offsets_pixels"])) for v in views])

    def render(mesh):
        rays = grids.reshape(-1,grids.shape[-2],2)
        return foreground(mesh,rays,0.,gate).reshape(len(views),-1)

    cases = []
    for depth, shift in ((.5,0.),(.75,.0055),(.99,.0055),(1.,.0055),(1.01,.0055),(20.,0.)):
        files = []
        for widths in ([0,0],[1,1],[2,2],[.5,3.5],[3.5,.5]):
            mesh, edges, digest = fixture(widths,depth,backing_z_m=shift)
            files.append(digest)
            plate = mesh.vertices[-8:]
            bounds = np.array([plate.min(axis=0),plate.max(axis=0)])
            if widths == [0,0]:
                reference = render(mesh)
                rows = []
                continue
            measured = abs(render(mesh)-reference).max(axis=1)
            predicted = [peak(edges,g,bounds,gate) for g in grids]
            rows.append(dict(widths_um=widths,predicted=predicted,observed=measured.tolist()))
        cases.append(dict(depth_um=depth,shift_z_m=shift,bounds_m=bounds.tolist(),
                          files=files,results=rows))
    return dict(schema="daedalus.seam_backing.v1",parent_sha256=PARENT,model_sha256=MODEL,
                camera_sha256=PIN,gate_m=gate,threshold=prior["threshold"],
                view_order=[[v["center_xz_m"],v["roll_deg"]] for v in views],cases=cases)


if __name__ == "__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
