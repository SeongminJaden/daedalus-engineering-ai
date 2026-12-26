"""Measure full-depth radial clearance to tilted cylindrical gauge axes."""
import hashlib
import json

import numpy as np

from scripts.check_workcell_full_depth_gauge import closest_surface, RADIUS_M, SOURCE
from scripts.compare_complex_bore_return import load, mesh_at
from scripts.compare_complex_camera_pair import source_bytes
from scripts.screen_complex_bushing_quantization import quantize

POSES = [(0., 0.)] + [(tilt, azimuth) for tilt in (.05, .07, .1) for azimuth in (0., 90., 180., 270.)]


def gauge(triangles, origin, tilt_deg, azimuth_deg, radius=RADIUS_M):
    if (not np.isfinite([tilt_deg, azimuth_deg, radius]).all() or not 0 <= tilt_deg < 90 or radius <= 0):
        raise ValueError("Invalid gauge")
    theta, phi = np.deg2rad([tilt_deg, azimuth_deg])
    axis = np.array([np.sin(theta)*np.cos(phi), np.cos(theta), np.sin(theta)*np.sin(phi)])
    basis_u = np.array([1., 0., 0.])
    if abs(axis @ basis_u) > .9:
        basis_u = np.array([0., 0., 1.])
    basis_u -= (basis_u @ axis)*axis
    basis_u /= np.linalg.norm(basis_u)
    basis_v = np.cross(basis_u, axis)
    basis = np.column_stack([basis_u, axis, basis_v])
    origin = np.asarray(origin, dtype=float)
    if origin.shape != (3,) or not np.isfinite(origin).all():
        raise ValueError("Invalid origin")
    local = (np.asarray(triangles)-origin) @ basis
    distance, face, point = closest_surface(local, [0, 0])
    witness = origin+basis @ np.asarray(point)
    on_axis = origin+axis*((witness-origin) @ axis)
    return dict(clearance_um=(distance-radius)*1e6, face_index=face,
                witness_m=witness.tolist(), axis_point_m=on_axis.tolist())


def audit(candidate=None):
    raw = source_bytes(SOURCE)
    if candidate is None:
        candidates = {"source": raw, **{str(b): quantize(raw, b)[0] for b in (12, 14)}}
    else:
        from scripts.prepare_animated_slide import parse
        from scripts.audit_workcell_motion_return_quality import check_static_bushings
        doc, _ = parse(candidate)
        if doc.get("animations"):
            raise ValueError("Provide a static GLB for tilted gauge review")
        check_static_bushings(candidate)
        candidates = {"source": raw, "returned": candidate}
    labels = [k for k in candidates if k != "source"]
    scenes = {k: load(v) for k, v in candidates.items()}
    names = sorted(n for n in scenes["source"].graph.nodes_geometry if n.startswith("bushing-"))
    if len(names) != 36:
        raise ValueError("Unexpected bushing roster")
    rows, summaries = [], []
    meshes = {k: {n: mesh_at(scene, n) for n in names} for k, scene in scenes.items()}
    if any(mesh is None for group in meshes.values() for mesh in group.values()):
        raise ValueError("Missing bushing")
    for tilt, azimuth in POSES:
        group = []
        worst = {}
        for name in names:
            origin = meshes["source"][name].bounds.mean(axis=0)
            values = {k: gauge(group_mesh[name].triangles, origin, tilt, azimuth)
                      for k, group_mesh in meshes.items()}
            ref = values["source"]["clearance_um"]
            row = dict(node=name, tilt_deg=tilt, azimuth_deg=azimuth,
                       clearance_um={k: v["clearance_um"] for k, v in values.items()})
            rows.append(row)
            group.append(row)
            for label in labels:
                value = values[label]["clearance_um"]
                if (ref > 0) != (value > 0):
                    severity = abs(value-ref)
                    if label not in worst or severity > worst[label]["absolute_delta_um"]:
                        worst[label] = dict(node=name, absolute_delta_um=severity,
                                            source=values["source"], candidate=values[label])
        summaries.append(dict(tilt_deg=tilt, azimuth_deg=azimuth, witnesses=worst,
            sign_changes={k: sum((r["clearance_um"]["source"] > 0) != (r["clearance_um"][k] > 0)
                                 for r in group) for k in labels},
            minimum_um={k: min(r["clearance_um"][k] for r in group) for k in candidates}))
    return dict(schema="daedalus.workcell_tilted_gauge.v1", radius_m=RADIUS_M,
                hashes={k: hashlib.sha256(v).hexdigest() for k, v in candidates.items()},
                summaries=summaries, rows=rows, scope="Infinite cylindrical axis through each source "
                "bushing midpoint, Euclidean radial distance to all surface triangles. Fixed sampled "
                "tilts only. No finite insertion path, contact force or service output is assessed.")


if __name__ == "__main__":
    import argparse
    from pathlib import Path
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", type=Path, nargs="?", help="Local static GLB")
    args = parser.parse_args()
    print(json.dumps(audit(args.candidate.read_bytes() if args.candidate else None), indent=2, allow_nan=False))
