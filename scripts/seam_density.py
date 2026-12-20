"""Compare midpoint grids with continuous pixel coverage on tilted inspection jaws."""
from pathlib import Path
import json

import numpy as np

from scripts.seam_tilt import MODEL, PIN, ROOT, fixture, model, plane_peak, samples

PARENT = "ab9515930a00fb756c8c8d601506d4cb8b9385771e569d9673f2e2c4a4d47c02"
SIDES = (8, 12, 16, 24, 32, 48, 64)


def clip(poly, normal, offset):
    """Intersect a convex pixel polygon with normal dot point <= offset."""
    result = []
    for a, b in zip(poly, poly[1:] + poly[:1]):
        da, db = normal @ a - offset, normal @ b - offset
        if (da <= 0) != (db <= 0):
            result.append(a + (b-a) * (da/(da-db)))
        if db <= 0:
            result.append(b)
    return result


def area(poly):
    if len(poly) < 3:
        return 0.
    x, z = (np.asarray(poly)-poly[0]).T
    return abs(float(x @ np.roll(z,-1) - z @ np.roll(x,-1))) / 2


def continuous(edges, plate, gate, pixels):
    # This study uses a descending plane. The visible gap ends at the gate crossing.
    lo, hi = plate.min(axis=0), plate.max(axis=0)
    front = [plate[plate[:,0] == x,1].min() for x in (lo[0],hi[0])]
    if not (front[0] > gate > front[1] and lo[0] < 0 < edges[1,:,0].max() < hi[0]
            and np.all(edges[0,:,0] == 0) and np.all(edges[1,:,0] >= 0)
            and max(lo[2],edges[:,0,1].max()) <= pixels[:,:,1].min()
            and pixels[:,:,1].max() <= min(hi[2],edges[:,1,1].min())):
        raise ValueError("Requires a descending plate spanning the sampled jaw opening")
    crossing = lo[0] + (hi[0]-lo[0]) * (front[0]-gate)/(front[0]-front[1])
    a, b = edges[1]
    slope = (b[0]-a[0])/(b[1]-a[1])
    cuts = [(np.array([-1.,0.]),0.), (np.array([1.,0.]),crossing),
            (np.array([1.,-slope]),a[0]-a[1]*slope)]
    fractions = []
    for pixel in pixels:
        poly = list(pixel)
        for normal, offset in cuts:
            poly = clip(poly,normal,offset)
        fractions.append(area(poly)/area(pixel))
    return max(fractions)


def study():
    model.checked(Path(model.__file__),MODEL)
    parent = json.loads(model.checked(ROOT/"workcell-seam-tilt-v1.json",PARENT))
    spec = json.loads(model.checked(ROOT/"workcell-seam-diagnostics-v1.json",PIN))
    gate = parent["gate_m"]
    rows = []
    for case in parent["cases"]:
        slope = case["slope"]
        if slope >= 0:
            continue
        crossing = case["nominal_crossing_um"]
        for row in case["results"]:
            mesh,edges,digest = fixture(row["widths_um"],gate*1e6-slope*crossing,slope=slope)
            if digest != row["sha256"]:
                raise ValueError("Jaw mesh changed")
            plate = mesh.vertices[-8:]
            for index,(center,roll) in enumerate(parent["view_order"]):
                view = dict(camera_center_xz_m=center,roll_deg=roll,offsets_pixels=spec["views"][0]["offsets_pixels"])
                grids = {n:samples(dict(spec,subrays_per_side=n),view) for n in SIDES}
                # Four midpoint samples at quarter pitch give corners after doubling about the center.
                mid = samples(dict(spec,subrays_per_side=2),view)[:,[0,1,3,2]]
                pixels = 2*mid-mid.mean(axis=1,keepdims=True)
                peaks = [plane_peak(edges,g,plate,gate) for g in grids.values()]
                if peaks[SIDES.index(16)] != row["observed"][index]:
                    raise ValueError("Archived triangle result differs")
                rows.append(dict(mesh_sha256=digest,view_index=index,crossing_um=crossing,
                                 peaks=peaks,continuous=continuous(edges,plate,gate,pixels)))
    return dict(schema="daedalus.seam_density.v1",parent_sha256=PARENT,model_sha256=MODEL,
                camera_sha256=PIN,threshold=parent["threshold"],sides=list(SIDES),results=rows)


if __name__ == "__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
