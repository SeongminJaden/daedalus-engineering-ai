"""Camera registration sensitivity for continuous coverage of a tilted jaw gap."""
from hashlib import sha256
import json
from pathlib import Path

from scripts import seam_density as density

PARENT = "e02a75351fa0097fc91e11e8149b1739153812f62cb40617cc9a6e32d9168122"
ROLLS = (36.5, 36.9, 37., 37.1, 37.5)
SHIFTS_UM = (-1., -.25, 0., .25, 1.)


def pixels(spec, center, roll, shift_um):
    view = dict(camera_center_xz_m=[center[0]+shift_um*1e-6,center[1]],roll_deg=roll,
                offsets_pixels=spec["views"][0]["offsets_pixels"])
    mid = density.samples(dict(spec,subrays_per_side=2),view)[:,[0,1,3,2]]
    return 2*mid-mid.mean(axis=1,keepdims=True)


def study():
    checked = density.model.checked
    prior = json.loads(checked(density.ROOT/"workcell-seam-density-v1.json",PARENT))
    tilt = json.loads(checked(density.ROOT/"workcell-seam-tilt-v1.json",prior["parent_sha256"]))
    spec = json.loads(checked(density.ROOT/"workcell-seam-diagnostics-v1.json",prior["camera_sha256"]))
    geometry = {}
    for case in tilt["cases"]:
        slope = case["slope"]
        if slope >= 0:
            continue
        depth = tilt["gate_m"]*1e6 - slope*case["nominal_crossing_um"]
        for row in case["results"]:
            mesh,edges,sha = density.fixture(row["widths_um"],depth,slope=slope)
            if sha != row["sha256"]:
                raise ValueError("Changed jaw geometry")
            geometry[sha] = edges,mesh.vertices[-8:]
    rows = []
    for ref in prior["results"]:
        center, roll = tilt["view_order"][ref["view_index"]]
        if roll != 37.:
            continue
        edges, plate = geometry[ref["mesh_sha256"]]
        peaks = [[density.continuous(edges,plate,tilt["gate_m"],pixels(spec,center,r,x))
                  for x in SHIFTS_UM] for r in ROLLS]
        if abs(peaks[ROLLS.index(roll)][SHIFTS_UM.index(0.)]-ref["continuous"]) > 1e-12:
            raise ValueError("Reference camera registration changed")
        rows.append(dict(mesh_sha256=ref["mesh_sha256"],view_index=ref["view_index"],
                         crossing_um=ref["crossing_um"],peaks=peaks))
    return dict(schema="daedalus.seam_tilt_registration.v1",parent_sha256=PARENT,
                integration_sha256=sha256(Path(density.__file__).read_bytes()).hexdigest(),
                rolls_deg=list(ROLLS),shift_x_um=list(SHIFTS_UM),threshold=prior["threshold"],results=rows)


if __name__ == "__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
