"""Bound projected pin clearance after snapping the full source scene to a planar grid."""
import json
from hashlib import sha256

import numpy as np

from scripts.workcell_comparison import ROOT, ROSTER, load, placement_checks


def snap(xz, pitch_um, phase):
    if not np.isfinite(pitch_um) or pitch_um <= 0 or not 0 <= phase < 1:
        raise ValueError("Expected positive pitch and a fractional origin")
    step = pitch_um * 1e-6
    return (np.rint(xz / step - phase) + phase) * step


def trial(raw, centers, baseline, pitch_um, phase):
    scene = load(raw)
    for mesh in scene.geometry.values():
        mesh.vertices[:, [0, 2]] = snap(mesh.vertices[:, [0, 2]], pitch_um, phase)
    blob = scene.export(file_type="glb", include_normals=False)
    decoded = load(blob)
    if set(decoded.geometry) != set(scene.geometry):
        raise ValueError("Changed geometry roster")
    if set(decoded.graph.nodes_geometry) != set(scene.graph.nodes_geometry):
        raise ValueError("Changed node roster")
    for node in scene.graph.nodes_geometry:
        pose, key = scene.graph[node]
        after, decoded_key = decoded.graph[node]
        if key != decoded_key or not np.array_equal(pose, after):
            raise ValueError("Changed instance transform or mesh binding")
    for name, mesh in scene.geometry.items():
        out = decoded.geometry[name]
        if (np.abs(mesh.vertices).max() >= 2 or not np.array_equal(mesh.faces, out.faces)
                or not np.array_equal(mesh.vertices.astype(np.float32), out.vertices)):
            raise ValueError("Expected matching triangles and float32 positions below two metres")
    check = placement_checks(decoded, centers)
    if check["status"] != "measured":
        raise ValueError("Unregistered decoded scene")
    # Below 2 m, float32 storage adds at most 2^-24 m per coordinate.
    bound = 2**0.5 * (pitch_um / 2 + 1e6 * 2**-24)
    gaps = check["radial_gap_um"]
    shift = max(abs(gaps[k] - baseline[k]) for k in centers)
    if shift > bound + 1e-8:
        raise ValueError("Clearance changed beyond the vertex displacement bound")
    return dict(pitch_um=pitch_um, phase=phase, decoded_glb_sha256=sha256(blob).hexdigest(),
                projected_bound_um=bound, guaranteed_positive=sum(g > bound for g in baseline.values()),
                max_gap_change_um=shift, min_gap_um=min(gaps.values()), closed=check["closed"],
                closed_and_clear=check["closed_and_clear"], blocked=sorted(k for k in gaps if gaps[k] <= 0))


def study():
    raw = (ROOT / "complex-workcell-001.glb").read_bytes()
    ref = json.loads((ROOT / "workcell-web-400.json").read_bytes())["geometry"]["source"]
    if sha256(raw).hexdigest() != ref["sha256"]:
        raise ValueError("Changed source")
    source = load(raw)
    if any(not np.array_equal(source.graph[n][0], np.eye(4)) for n in source.graph.nodes_geometry):
        raise ValueError("Expected world coordinates")
    centers = {k: source.geometry[k].bounds.mean(axis=0) for k in sorted(ROSTER)}
    baseline = placement_checks(source, centers)["radial_gap_um"]
    return dict(schema="daedalus.workcell_position_grid.v1", source_sha256=ref["sha256"],
                pin_diameter_mm=19.96, source_min_gap_um=min(baseline.values()),
                trials=[trial(raw, centers, baseline, pitch, phase)
                        for pitch in (20, 40, 80) for phase in (0, .5)],
                scope="Local world XZ snapping with unchanged axes and faces. Projected surface test only.")


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, allow_nan=False))
