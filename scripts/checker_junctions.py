"""Four-sample checker junctions at fixed grid locations on each decoded target plane."""
import argparse
from hashlib import sha256
import io
import json
from pathlib import Path
import zipfile

import numpy as np
import trimesh

if __package__:
    from .evaluate_beta_texture import probe_rgb
else:
    from evaluate_beta_texture import probe_rgb

ROOT = Path(__file__).resolve().parents[1]/"docs/physical_ai"
PANEL = "e78f09a06ae1989bdbacdbaebee4fd6da7e7ecbbd1a6d0323d6a9b976bdc6953"


def junctions(samples):
    """Count missing, alternating and polarity-correct junctions separately."""
    v = np.asarray(samples)
    if v.ndim != 2 or min(v.shape) < 2:
        raise ValueError("Expected a 2D array of cells")
    corners = np.stack([v[:-1,:-1], v[1:,1:], v[1:,:-1], v[:-1,1:]])
    valid = np.isfinite(corners).all(axis=0)
    a,b,c,d = corners >= 128
    alternating = valid & (a == b) & (c == d) & (a != c)
    # First sample is the lower left of the target (white).
    expected = np.indices(valid.shape).sum(axis=0) % 2 == 0
    return dict(total=valid.size, unresolved=int((~valid).sum()),
                alternating=int(alternating.sum()), correct=int((alternating & (a == expected)).sum()))


def measure(blob, digest, panel=False):
    if sha256(blob).hexdigest() != digest:
        raise ValueError("Unexpected GLB")
    scene = trimesh.load_scene(io.BytesIO(blob), file_type="glb", process=False)
    node = "inspection-grid-0000" if panel else "inspection-target"
    transform, name = scene.graph[node]
    target = scene.geometry[name].copy().apply_transform(transform)
    if np.ptp(target.vertices[:,2]) > 1e-9:
        raise ValueError("Non-planar target")
    image = target.visual.material.baseColorTexture.convert("RGB")
    origin, pitch = (0., 1/32) if panel else (-.032, .002)
    z = float(target.vertices[0,2])
    phases = []
    for dx,dy in ((.37,.61), (.69,.41), (.19,.31)):
        cells = np.full((32,32), np.nan)
        for j,i in np.ndindex(cells.shape):
            point = np.array([origin+(i+dx)*pitch, origin+(j+dy)*pitch, z])
            hit = probe_rgb(target, point, image)
            if hit["status"] == "measured":
                cells[j,i] = hit["rgb"][0]
        phases.append(dict(cell_offset=[dx,dy], resolved_cells=int(np.isfinite(cells).sum()),
                           **junctions(cells)))
    return dict(sha256=digest, image_px=image.size, plane_z_m=z, phases=phases)


def study(export):
    prior = json.loads((ROOT/"inspection-stage-web-348.json").read_text())["measurements"]
    with zipfile.ZipFile(ROOT/"inspection-stage-001.zip") as archive:
        source = archive.read("inspection-stage.glb")
    with zipfile.ZipFile(ROOT/"app-workcell-001.zip") as archive:
        panel = archive.read("inspection-grid-4.glb")
    return dict(schema="daedalus.checker_junctions.v1",
                offline_panel=measure(panel, PANEL, True),
                stage_source=measure(source, prior["source"]["sha256"]),
                web_348=measure(export.read_bytes(), prior["returned"]["sha256"]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("export", type=Path)
    print(json.dumps(study(parser.parse_args().export), indent=2, sort_keys=True, allow_nan=False))
