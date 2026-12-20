"""Screen deep-backed jaw controls for registration-stable pixel coverage."""
import json
from pathlib import Path

import numpy as np

from scripts import seam_density as density
from scripts.replay_seam_bundle import foreground
from scripts.seam_tilt_registration import pixels

PARENT = "c9ddcd473050195612b1e865d44852898b3cbf57e7844166fd978d1e827196b3"


def opening(edges, pixels):
    """Continuous fractions between a fixed zero edge and a linear taper."""
    a, b = edges[1]
    if not (np.all(edges[0,:,0] == 0) and np.all(edges[1,:,0] >= 0)
            and edges[:,0,1].max() <= pixels[:,:,1].min()
            and edges[:,1,1].min() >= pixels[:,:,1].max()):
        raise ValueError("Pixel field must lie within the jaw span")
    if a[0] == b[0] == 0:
        return np.zeros(len(pixels))
    slope = (b[0]-a[0])/(b[1]-a[1])
    result = []
    for pixel in pixels:
        poly = density.clip(list(pixel),np.array([-1.,0.]),0.)
        poly = density.clip(poly,np.array([1.,-slope]),a[0]-slope*a[1])
        result.append(density.area(poly)/density.area(pixel))
    return np.array(result)


def study():
    checked = density.model.checked
    root = density.ROOT
    prior = json.loads(checked(root/"workcell-seam-tilt-registration-v1.json",PARENT))
    checked(Path(density.__file__),prior["integration_sha256"])
    source = json.loads(checked(root/"workcell-seam-density-v1.json",prior["parent_sha256"]))
    tilt = json.loads(checked(root/"workcell-seam-tilt-v1.json",source["parent_sha256"]))
    spec = json.loads(checked(root/"workcell-seam-diagnostics-v1.json",source["camera_sha256"]))
    case, = [c for c in tilt["cases"] if c["slope"] < 0 and c["nominal_crossing_um"] == 1.6]
    depth = 2.
    gate = tilt["gate_m"]
    views = [(center,r,x) for center,roll in tilt["view_order"] if roll == 37.
             for r in prior["rolls_deg"] for x in prior["shift_x_um"]]
    fields = [pixels(spec,*v) for v in views]
    grids = [density.samples(spec,dict(camera_center_xz_m=[c[0]+x*1e-6,c[1]],roll_deg=r,
                            offsets_pixels=spec["views"][0]["offsets_pixels"])) for c,r,x in views]
    rows = []
    for widths in ([0,0],*[row["widths_um"] for row in case["results"]]):
        mesh,edges,digest = density.fixture(widths,depth,slope=case["slope"])
        if mesh.vertices[-8:,1].min() <= gate:
            raise ValueError("Backing enters foreground")
        analytic = np.stack([opening(edges,p) for p in fields])
        measured = np.stack([foreground(mesh,g,0.,gate) for g in grids])
        if widths == [0,0]:
            if analytic.any() or not np.all(measured == 1.):
                raise ValueError("Closed reference must fill the pixel field")
            reference = measured
            reference_sha = digest
            continue
        exact = analytic.max(axis=1)
        sampled = abs(reference-measured).max(axis=1)
        rows.append(dict(widths_um=widths,mesh_sha256=digest,continuous=exact.tolist(),
                         sampled=sampled.tolist(),minimum_margin=float(exact.min()-prior["threshold"]),
                         worst_view_index=int(exact.argmin())))
    return dict(schema="daedalus.seam_deep_jaw.v1",parent_sha256=PARENT,reference_sha256=reference_sha,
                depth_um=depth,slope=case["slope"],gate_m=gate,threshold=prior["threshold"],
                views=[list(v) for v in views],results=rows)


if __name__ == "__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
