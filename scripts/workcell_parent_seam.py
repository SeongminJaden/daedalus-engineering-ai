"""Test exact seam welding without closing a small physical gap."""
from hashlib import sha256
from io import BytesIO
import json

import numpy as np
import trimesh

from scripts.workcell_parent_merged import TARGET, components, fixture, guided_margin_um, merge, variant


def duplicate_face(mesh, gap_um):
    faces = mesh.faces.copy()
    patch = mesh.vertices[faces[0]].copy()
    patch[:, 0] += gap_um * 1e-6
    faces[0] = np.arange(3) + len(mesh.vertices)
    return trimesh.Trimesh(np.vstack((mesh.vertices, patch)), faces, process=False)


def weld_exact(mesh):
    if not np.isfinite(mesh.vertices).all():
        raise ValueError("Nonfinite coordinates")
    vertices, indices = np.unique(np.asarray(mesh.vertices), axis=0, return_inverse=True)
    faces = indices.reshape(-1)[mesh.faces]
    if np.any(np.diff(np.sort(faces, axis=1), axis=1) == 0):
        raise ValueError("Welding collapses a triangle")
    return trimesh.Trimesh(vertices, faces, process=False)


def study():
    base, source, reference = fixture()
    results = []
    for shift, gap in [(0, 0), (500, 0), (500, 2)]:
        scene = trimesh.load_scene(BytesIO(variant(source, TARGET, shift, True)), file_type="glb", process=False)
        mesh = merge(scene)
        seam = duplicate_face(mesh, gap)
        blob = seam.export(file_type="glb", include_normals=False)
        saved = trimesh.load_mesh(BytesIO(blob), file_type="glb", process=False)
        repaired = weld_exact(saved)
        row = dict(shift_um=shift, seam_offset_um=gap, candidate_sha256=sha256(blob).hexdigest(),
                   before_closed=bool(saved.is_watertight), after_closed=bool(repaired.is_watertight),
                   merged_vertices=len(saved.vertices)-len(repaired.vertices), blocked=None,
                   minimum_clearance_um=None)
        if repaired.is_watertight:
            parts = components(repaired, reference)
            margins = {k: float(guided_margin_um(v, reference[k], (0., 0.), 9.6)) for k, v in parts.items()}
            row.update(registered=len(parts), blocked=sorted(k for k, v in margins.items() if v <= 0),
                       minimum_clearance_um=min(margins.values()))
        else:
            row.update(rejection="open_surface")
        results.append(row)
    return dict(schema="daedalus.parent_seam.v1", source_sha256=base["source_sha256"],
                pin_radius_mm=9.6, results=results)


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, sort_keys=True, allow_nan=False))
