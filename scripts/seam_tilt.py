"""Measure the effect of a sloped jaw backing on the foreground depth gate."""
import json
from pathlib import Path

import numpy as np

from scripts.seam_backing import MODEL, PIN, ROOT, fixture, foreground, model, peak, samples

PARENT = "f9ae8c99a24590a9d90e6494aa2124107d17c44e33ae95b1dad2085f43c4cef0"


def plane_peak(edges, rays, plate, gate):
    """Interpolate across a rectangular plate sheared in Y as a function of X."""
    lo, hi = plate.min(axis=0), plate.max(axis=0)
    if lo[1] < 0 or gate < 0 or not np.isfinite(plate).all() or not np.isfinite(gate):
        raise ValueError("Expected finite recessed backing and gate")
    if plate.shape != (8,3) or np.any(lo >= hi):
        raise ValueError("Degenerate plate")
    depths = []
    for x in (lo[0],hi[0]):
        side = plate[plate[:,0] == x]
        if len(side) != 4 or len(np.unique(side[:,1])) != 2:
            raise ValueError("Expected two depths at each X endpoint")
        corners = {(y,z) for y in (side[:,1].min(),side[:,1].max()) for z in (lo[2],hi[2])}
        if set(map(tuple,side[:,1:])) != corners:
            raise ValueError("Expected an axis-aligned rectangular footprint")
        depths.append(side[:,1].min())
    depth = np.interp(rays[...,0], [lo[0],hi[0]], depths)
    inside = ((rays >= lo[[0,2]]) & (rays <= hi[[0,2]])).all(axis=-1)
    return model.opening_peak(edges,np.where((inside & (depth <= gate))[...,None],edges[0,0],rays))


def study():
    model.checked(Path(model.__file__),MODEL)
    prior = json.loads(model.checked(ROOT/"workcell-seam-backing-v1.json",PARENT))
    spec = json.loads(model.checked(ROOT/"workcell-seam-diagnostics-v1.json",PIN))
    gate = prior["gate_m"]
    grids = np.stack([samples(spec,dict(camera_center_xz_m=center,roll_deg=roll,
                      offsets_pixels=spec["views"][0]["offsets_pixels"])) for center,roll in prior["view_order"]])

    def render(mesh):
        rays = grids.reshape(-1,grids.shape[-2],2)
        return foreground(mesh,rays,0.,gate).reshape(len(grids),-1)

    cases = []
    for slope in (-.12,.12):
        for crossing in (.4,1.6):
            depth = gate*1e6 - slope*crossing
            rows = []
            for widths in ([0,0],*[r["widths_um"] for r in prior["cases"][0]["results"]]):
                mesh, edges, digest = fixture(widths,depth,slope=slope)
                plate = mesh.vertices[-8:]
                bounds = np.stack([plate.min(axis=0),plate.max(axis=0)])
                if widths == [0,0]:
                    reference = render(mesh)
                    reference_sha = digest
                    continue
                measured = abs(render(mesh)-reference).max(axis=1)
                rows.append(dict(widths_um=widths,sha256=digest,observed=measured.tolist(),
                                 flat=[peak(edges,g,bounds,gate) for g in grids],
                                 tilted=[plane_peak(edges,g,plate,gate) for g in grids]))
            cases.append(dict(slope=slope,nominal_crossing_um=crossing,reference_sha256=reference_sha,
                              decoded_bounds_m=bounds.tolist(),results=rows))
    return dict(schema="daedalus.seam_tilt.v1",parent_sha256=PARENT,model_sha256=MODEL,
                camera_sha256=PIN,gate_m=gate,threshold=prior["threshold"],
                view_order=prior["view_order"],cases=cases)


if __name__ == "__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
