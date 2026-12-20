"""Audit the synthetic five-slot pitch assumption against archived WEB 400 sections."""
from hashlib import sha256
import json
from pathlib import Path

import numpy as np
import trimesh

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT/"docs/physical_ai"
LIMIT = 0.001


def fit(centers):
    z = np.asarray(centers,dtype=float)
    if z.shape!=(8,) or not np.isfinite(z).all() or np.any(np.diff(z)>=0):
        raise ValueError("Expected eight ordered cable centers")
    residual = z-(103-9*np.arange(8))
    return [float(np.ptp(residual[i:i+5])/2) for i in range(4)]


def sections(path,digest,stations=range(100,1051,5)):
    if sha256(path.read_bytes()).hexdigest()!=digest:
        raise ValueError("Unexpected workcell")
    tracks = {}
    for mesh in trimesh.load_scene(path,process=False).dump():
        key = mesh.metadata.get("name","")
        if key.startswith("cable-"):
            if key in tracks:
                raise ValueError("Duplicate cable")
            tracks[key] = mesh
    if set(tracks)!={f"cable-{i}" for i in range(8)}:
        raise ValueError("Unexpected cable set")
    rows = []
    for x in stations:
        centers = []
        for i in range(8):
            segments = trimesh.intersections.mesh_plane(tracks[f"cable-{i}"],[1,0,0],[x/1000,0,0])
            if not len(segments):
                raise ValueError("Missing cable section")
            z = segments[:,:,2]
            centers.append(float((z.min()+z.max())*500))
        rows.append(dict(x_mm=x,centers_mm=centers,residual_mm=fit(centers)))
    return summarize(rows,digest)


def summarize(rows,digest):
    values = np.array([r["residual_mm"] for r in rows])
    i,j = np.unravel_index(values.argmax(),values.shape)
    return dict(sha256=digest,windows=values.size,within_limit=int((values<=LIMIT).sum()),
                max_residual_mm=float(values[i,j]),worst_x_mm=rows[i]["x_mm"],
                worst_first_cable=int(j),sections=rows)


def study():
    archive = json.loads((DATA/"workcell-web-400-cable-distance.json").read_bytes())
    files = ROOT/"artifacts/beta/complex-workcell-001"
    return dict(schema="daedalus.jacket_pitch.v1",job=400,limit_mm=LIMIT,
                source=sections(DATA/"complex-workcell-001.glb",archive["source"]["sha256"]),
                export=sections(files/"workcell_glb.low.glb",archive["export"]["sha256"]),
                scope="Projected Z extent midpoints at sampled X stations. Each consecutive five-strand "
                      "window fits a separate translation of the 9 mm pitch template.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,allow_nan=False))
