"""Compare local and distant binary32 serialization of a displaced triangle."""
import argparse
from hashlib import sha256
from io import BytesIO
import json

import numpy as np
import trimesh

from scripts.check_seam_pair import compare
from scripts.workcell_parent_merged import TARGET, components, fixture, guided_margin_um, merge, variant
from scripts.workcell_parent_seam import duplicate_face, weld_exact


def round_trip(mesh, origin_m, gap_um):
    seam = duplicate_face(mesh, gap_um)
    seam.apply_translation([origin_m, 0, 0])
    blob = seam.export(file_type="glb", include_normals=False)
    saved = trimesh.load_mesh(BytesIO(blob), file_type="glb", process=False)
    saved.apply_translation([-origin_m, 0, 0])
    if not np.array_equal(saved.faces, seam.faces) or len(saved.vertices) != len(seam.vertices):
        raise ValueError("Expected unchanged vertex indexing")
    patch = saved.vertices[-3:] - saved.vertices[mesh.faces[0]]
    return blob, saved, np.linalg.norm(patch, axis=1)*1e6


def study(*, preflight=False):
    base, source, reference = fixture()
    scene = trimesh.load_scene(BytesIO(variant(source, TARGET, 500, True)), file_type="glb", process=False)
    mesh = merge(scene)
    results = []
    for origin in (0, 64, 4096):
        control, _, _ = round_trip(mesh, origin, 0)
        shifted, saved, offsets = round_trip(mesh, origin, 2)
        if preflight:
            results.append(compare(control, shifted))
            continue
        welded = weld_exact(saved)
        row = dict(x_origin_m=origin, control_sha256=sha256(control).hexdigest(),
                   shifted_sha256=sha256(shifted).hexdigest(),
                   identical_bytes=control == shifted, recovered_offsets_um=offsets.tolist(),
                   closed_after_welding=bool(welded.is_watertight), blocked=None)
        if welded.is_watertight:
            parts = components(welded, reference)
            margins = {k: float(guided_margin_um(v, reference[k], (0., 0.), 9.6)) for k, v in parts.items()}
            row.update(blocked=sorted(k for k, v in margins.items() if v <= 0),
                       minimum_clearance_um=min(margins.values()))
        results.append(row)
    if preflight:
        return dict(schema="daedalus.seam_preflight.v1", source_sha256=base["source_sha256"],
                    expected_offset_um=2, allowed_error_um=.1, results=results)
    return dict(schema="daedalus.seam_precision.v1", source_sha256=base["source_sha256"],
                patch_offset_um=2, bore_offset_um=500, pin_radius_mm=9.6, results=results)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preflight", action="store_true", help="Compare the input pairs before welding")
    print(json.dumps(study(preflight=parser.parse_args().preflight), indent=2, sort_keys=True, allow_nan=False))
