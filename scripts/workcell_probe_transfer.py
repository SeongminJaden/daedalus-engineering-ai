"""Transfer the source-relative WEB 400 probe to the archived WEB 415 placement."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.workcell_probe_registration import (
    ROOT, SOURCE, EXPORT, SPANS, ROTATIONS, GRID_UM, bushings, load, sample, summarize,
)

REGISTRATION = "25fe6865eba590434d86631c94d8d395bb6635742300f311a65d54b0a5ee3050"
CONTEXT = "f932bfdb909034f0a163aa0f6fcd8a307736a8da2c33f9a3af615b56d537b169"


def compare_sources(reference, placement, isolated):
    if not (np.array_equal(placement.faces, isolated.faces)
            and np.array_equal(placement.vertices, isolated.vertices)):
        raise ValueError("Isolated placement differs from workcell source")
    if not np.array_equal(reference.faces, placement.faces):
        raise ValueError("Source triangle indices differ")
    delta = placement.bounds.mean(axis=0) - reference.bounds.mean(axis=0)
    residual = np.linalg.norm(placement.vertices - reference.vertices - delta, axis=1).max()*1e6
    if not np.isfinite(residual) or residual > .1:
        raise ValueError("Source geometry differs after translation")
    return dict(translation_m=delta.tolist(), max_vertex_residual_um=float(residual))


def study(workcell, isolated):
    source = ROOT / "complex-workcell-001.glb"
    single = ROOT / "isolated-bushing-415-source.glb"
    context = load("bushing-web-415-context.json", CONTEXT)
    ref = load("workcell-probe-registration-v1.json", REGISTRATION)["sites"][0]
    files = dict(source400=source, export400=workcell, source415=single, export415=isolated)
    hashes = {key: sha256(path.read_bytes()).hexdigest() for key, path in files.items()}
    if hashes != dict(source400=SOURCE, export400=EXPORT, source415=context["source"]["sha256"],
                      export415=context["isolated"]["sha256"]):
        raise ValueError("Expected archived WEB 400 and 415 inputs")
    parts, returned = bushings(source), bushings(workcell)
    original = trimesh.load_scene(single, process=False).to_mesh()
    candidate = trimesh.load_scene(isolated, process=False).to_mesh()
    name, site = ref["name"], ref["site"]
    other = "bushing-3-0"
    alignment = compare_sources(parts[name], parts[other], original)
    rows = {}
    for key, part, mesh in (("reference400", parts[name], returned[name]),
                            ("placement400", original, returned[other]),
                            ("isolated415", original, candidate)):
        values = sample(part, mesh, site)
        rows[key] = dict(triangles=len(mesh.faces), **summarize(values))
    if abs(rows["reference400"]["min_deg"] - ref["min_deg"]) > 1e-6:
        raise ValueError("Reference tilt changed")
    return dict(schema="daedalus.probe_transfer.v1", sha256=hashes, context_sha256=CONTEXT,
                registration_sha256=REGISTRATION, reference=name, placement=other, site=site,
                alignment=alignment, source415_max_deg=float(sample(original, original, site).max()),
                grid_per_axis_um=GRID_UM, spans_mm=SPANS, rotations_deg=ROTATIONS,
                threshold_deg_exclusive=5, results=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workcell", type=Path)
    parser.add_argument("isolated", type=Path)
    args = parser.parse_args()
    print(json.dumps(study(args.workcell, args.isolated), indent=2, allow_nan=False))
