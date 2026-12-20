"""Compare sparse and supplemental world-frame cable section screens."""
from hashlib import sha256
from io import BytesIO
import json

import numpy as np
import trimesh

from scripts.separator_frame import DATA, LIMIT_MM, NAMES, SOURCE, STATIONS_M, landmarks

DENSE_M = tuple(sorted(set(STATIONS_M) | {x/1000 for x in range(10,1150,10)}))


def sample(blob):
    source = (DATA/"jacket-separator-001.glb").read_bytes()
    if sha256(source).hexdigest() != SOURCE:
        raise ValueError("Changed frame reference")
    baseline = landmarks(source,DENSE_M)
    current = landmarks(blob,DENSE_M)
    rows = {}
    for name in NAMES:
        delta = current[name]-baseline[name]
        sections = delta[2:].reshape(-1,2)
        sparse = sections[[DENSE_M.index(x) for x in STATIONS_M]]
        i,j = np.unravel_index(abs(sections).argmax(),sections.shape)
        rows[name] = dict(endpoint_max_mm=float(abs(delta[:2]).max()),
                          sparse_section_max_mm=float(abs(sparse).max()),
                          dense_section_max_mm=float(abs(sections[i,j])),
                          dense_peak_x_m=DENSE_M[i],axis="YZ"[j],signed_mm=float(sections[i,j]),
                          stations_over_limit=int((abs(sections).max(axis=1)>LIMIT_MM).sum()))
    def passes(field):
        return all(max(row["endpoint_max_mm"],row[field])<=LIMIT_MM for row in rows.values())
    return dict(schema="daedalus.separator_sampling.v1",source_sha256=SOURCE,
                candidate_sha256=sha256(blob).hexdigest(),limit_mm=LIMIT_MM,
                sparse_stations_m=STATIONS_M,dense_stations_m=DENSE_M,
                sparse_pass=passes("sparse_section_max_mm"),dense_pass=passes("dense_section_max_mm"),
                cables=rows,scope="Uncorrected section bounding-box centers. Sampled maxima only.")


def control(center_m=.610):
    source = (DATA/"jacket-separator-001.glb").read_bytes()
    scene = trimesh.load_scene(BytesIO(source),file_type="glb",process=False)
    pose,key = scene.graph["cable-4"]
    if not np.allclose(pose,np.eye(4)):
        raise ValueError("Expected world-aligned control")
    v = scene.geometry[key].vertices
    # Flat central 20 mm plateau, taper to zero at 30 mm from the center.
    v[:,2] -= .0006*np.clip((.030-abs(v[:,0]-center_m))/.020,0,1)
    return scene.export(file_type="glb")


if __name__ == "__main__":
    print(json.dumps(sample(control()),indent=2,allow_nan=False))
