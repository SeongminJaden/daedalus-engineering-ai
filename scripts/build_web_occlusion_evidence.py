"""Build a local, source-bound occlusion evidence packet for one supplied GLB."""
import argparse
import io
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.audit_complex_workcell_motion_return import audit as motion
from scripts.audit_web_occlusion_return import compare
from scripts.prepare_web_occlusion_workcell import SCREEN, digest, prepare


def observations(rows):
    """Describe differing rays without asserting a product defect or its cause."""
    out = []
    for row in rows:
        transitions = row["transitions"]
        lost = transitions.get("visible_to_occluded", 0) + transitions.get("visible_to_target_miss", 0)
        exposed = transitions.get("occluded_to_visible", 0)
        if lost:
            out.append(dict(view=row["view"], mechanism="source_visibility_lost", rays=lost))
        if exposed:
            out.append(dict(view=row["view"], mechanism="source_occlusion_lost", rays=exposed))
    return out


def screen_bounds(blob):
    scene = trimesh.load_scene(io.BytesIO(blob), file_type="glb", process=False)
    if SCREEN not in scene.graph.nodes_geometry:
        return None
    transform, geom = scene.graph[SCREEN]
    mesh = scene.geometry[geom].copy()
    mesh.apply_transform(transform)
    bounds = np.asarray(mesh.bounds, dtype=float)
    if bounds.shape != (2, 3) or not np.isfinite(bounds).all():
        return None
    return bounds


def diagnose(blob, measurement):
    source, _ = prepare()
    if (measurement.get("source_sha256") != digest(source)
            or measurement.get("supplied_sha256") != digest(blob)):
        raise ValueError("Occlusion measurement does not match source or return")
    if measurement.get("status") != "measured":
        return dict(status="unresolved", reason="visibility_unresolved")
    tracks = motion(blob)["tracks"]
    motion_errors = {name: row["max_error_mm"] for name, row in tracks.items()}
    a, b = screen_bounds(source), screen_bounds(blob)
    error = float(np.linalg.norm(a-b, axis=1).max()*1000) if a is not None and b is not None else None
    return dict(status="measured", screen_name_resolved=b is not None,
                screen_bound_error_mm=error, pin_motion_error_mm=motion_errors,
                scope="Named screen bounds and pin translations only. Renaming can hide a "
                      "screen; matching bounds do not prove matching surfaces or identify cause.")


def packet(blob, include_diagnostics=False, include_clearance=False, include_sweep=False, include_connectivity=False, include_temporal=False, include_bounds=False, include_surface=False):
    result = compare(blob)
    report = dict(schema="daedalus.web_occlusion_evidence.v1",
                  input_sha256=result["source_sha256"], supplied_sha256=result["supplied_sha256"],
                  measurement=result, observations=observations(result["rows"]),
                  service_provenance=None, elapsed_seconds=None, credit_debit=None,
                  scope="Local ray evidence only. Review geometry, camera, animation and service "
                        "receipt before making a product issue claim.")
    if include_diagnostics:
        report["diagnostics"] = diagnose(blob, result)
    if include_clearance:
        from scripts.audit_web_screen_clearance import compare as compare_clearance
        clearance = compare_clearance(blob)
        if (clearance["source_sha256"] != result["source_sha256"]
                or clearance["supplied_sha256"] != result["supplied_sha256"]):
            raise ValueError("Clearance measurement does not match source or return")
        report["screen_clearance"] = clearance
    if include_sweep:
        from scripts.bound_web_screen_sweep import bound
        sweep = bound(blob)
        if sweep.get("status") == "bounded":
            if (sweep["source_sha256"] != result["source_sha256"]
                    or sweep["supplied_sha256"] != result["supplied_sha256"]):
                raise ValueError("Sweep measurement does not match source or return")
        report["screen_sweep"] = sweep
    if include_connectivity:
        from scripts.audit_web_screen_connectivity import compare as compare_connectivity
        connectivity = compare_connectivity(blob)
        if (connectivity["source_sha256"] != result["source_sha256"]
                or connectivity["supplied_sha256"] != result["supplied_sha256"]):
            raise ValueError("Connectivity measurement does not match source or return")
        report["connectivity"] = connectivity
    if include_temporal:
        from scripts.audit_web_temporal_visibility import compare as compare_temporal
        temporal = compare_temporal(blob)
        if (temporal["source_sha256"] != result["source_sha256"]
                or temporal["supplied_sha256"] != result["supplied_sha256"]):
            raise ValueError("Temporal measurement does not match source or return")
        report["temporal_visibility"] = temporal
    if include_surface:
        from scripts.compare_web_screen_surface import compare as compare_surface
        surface = compare_surface(blob)
        if (surface["source_sha256"] != result["source_sha256"]
                or surface["supplied_sha256"] != result["supplied_sha256"]):
            raise ValueError("Screen surface measurement does not match packet assets")
        report["screen_surface"] = surface
    if include_bounds:
        from scripts.audit_web_scene_bounds import compare as compare_bounds
        scene_bounds = compare_bounds(blob)
        if (scene_bounds["source_sha256"] != result["source_sha256"]
                or scene_bounds["supplied_sha256"] != result["supplied_sha256"]):
            raise ValueError("Bounds measurement does not match source or return")
        report["scene_bounds"] = scene_bounds
    return report


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("candidate", type=Path)
    p.add_argument("--diagnose", action="store_true", help="Compare named screen bounds and pin motion")
    p.add_argument("--clearance", action="store_true", help="Measure sampled screen-to-pin surface gaps")
    p.add_argument("--sweep", action="store_true", help="Bound clearance between linear keyframes")
    p.add_argument("--connectivity", action="store_true", help="Compare per-node connectivity")
    p.add_argument("--temporal", action="store_true", help="Compare visibility at sampled clip times")
    p.add_argument("--bounds", action="store_true", help="Compare named world-space bounds")
    p.add_argument("--surface", action="store_true", help="Measure sampled screen surface and topology")
    args = p.parse_args()
    print(json.dumps(packet(args.candidate.read_bytes(), args.diagnose, args.clearance, args.sweep, args.connectivity, args.temporal, args.bounds, args.surface), indent=2, allow_nan=False))
