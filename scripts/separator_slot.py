"""Screen paired cable sections against hypothetical centered Z openings."""
from hashlib import sha256
from io import BytesIO
import json

import trimesh

from scripts.separator_sampling import DATA, DENSE_M, NAMES, SOURCE, landmarks

OPENINGS_MM = (6.05,6.10,6.15,6.20,6.25)


def study(blob):
    source = (DATA/"jacket-separator-001.glb").read_bytes()
    if sha256(source).hexdigest() != SOURCE:
        raise ValueError("Changed frame reference")
    before,after = [landmarks(b,DENSE_M,widths=True) for b in (source,blob)]
    rows = {}
    for name in NAMES:
        old,new = before[name][3::2],after[name][3::2]
        peak = int(new.argmax())
        rows[name] = dict(source_max_mm=float(old.max()),candidate_min_mm=float(new.min()),
                          candidate_max_mm=float(new[peak]),peak_x_m=DENSE_M[peak],
                          peak_change_mm=float(new[peak]-old[peak]),
                          openings=[dict(opening_mm=g,
                                         clear_to_blocked=int(((old<=g)&(new>g)).sum()),
                                         blocked_to_clear=int(((old>g)&(new<=g)).sum()),
                                         minimum_margin_mm=float(g-new[peak])) for g in OPENINGS_MM])
    return dict(schema="daedalus.separator_slot.v1",source_sha256=SOURCE,
                candidate_sha256=sha256(blob).hexdigest(),stations_m=DENSE_M,cables=rows,
                scope="Each section is centered independently in Z. Equality passes. "
                      "Sampled geometric screen only. No allowance for deformation or fixture pose.")


def control():
    scene = trimesh.load_scene(BytesIO((DATA/"jacket-separator-001.glb").read_bytes()),
                               file_type="glb",process=False)
    mesh = scene.geometry["cable-4"]
    z = mesh.vertices[:,2]
    center = (z.min()+z.max())/2
    z[:] = center+1.05*(z-center)
    return scene.export(file_type="glb")


if __name__ == "__main__":
    print(json.dumps(study(control()),indent=2,allow_nan=False))
