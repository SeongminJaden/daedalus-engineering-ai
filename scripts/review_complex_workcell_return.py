"""Review one supplied workcell against its pinned source without uploading it."""
import argparse
import hashlib
import json
from pathlib import Path

from scripts.check_complex_workcell_bore_resolution import PINS
from scripts.compare_complex_camera_pair import source_bytes, compare as camera
from scripts.compare_complex_workcell_connectivity import inspect_blob, compare_rows, WELD_M
from scripts.screen_complex_pin_ellipse import compare as ellipse
from scripts.compare_complex_bushing_colors import compare as colors, colors as read_colors
from scripts.screen_complex_camera_colors import summarize as summarize_camera_colors
from scripts.compare_complex_bushing_materials import compare as compare_materials
from scripts.compare_complex_pbr_factors import compare as compare_pbr


def review(name, blob, include_colors=False, include_materials=False, include_support=False, support_accel_xz=None):
    if support_accel_xz is not None:
        from scripts.screen_workcell_bushing_support import acceleration_vector
        support_accel_xz = acceleration_vector(support_accel_xz)
        include_support = True
    if include_support:
        from scripts.screen_workcell_bushing_support import SOURCE
        if name != SOURCE:
            raise ValueError("Support screen requires its registered source")
    raw = source_bytes(name)
    if len(blob) > 256 * 1024 * 1024:
        raise ValueError("GLB exceeds local size limit")
    source, supplied = inspect_blob(raw), inspect_blob(blob)
    topology = compare_rows(source, supplied)
    angular = ellipse(name, blob)
    try:
        image = camera(name, blob)
        views = {}
        for view in image["views"]:
            rows = [r for r in image["rows"] if r["view"] == view]
            transitions = {}
            for row in rows:
                for key, count in row["transitions"].items():
                    transitions[key] = transitions.get(key, 0) + count
            views[view] = dict(transitions=transitions, max_paired_visible_depth_error_mm=max(
                (r["max_paired_visible_depth_error_mm"] for r in rows
                 if r["max_paired_visible_depth_error_mm"] is not None), default=None))
        camera_result = dict(status="sampled", views=views)
    except (ValueError, KeyError) as exc:
        camera_result = dict(status="unresolved", reason=str(exc))
    result = dict(schema="daedalus.complex_workcell_review.v1", source=name,
                source_sha256=PINS[name], supplied_sha256=hashlib.sha256(blob).hexdigest(),
                topology=dict(weld_grid_m=WELD_M, **topology),
                ellipse=dict(unresolved_sections=angular["unresolved_sections"],
                             summaries=angular["summaries"]), camera=camera_result,
                service_provenance_verified=False,
                scope="Source-relative local topology, sampled pin ellipse and sparse camera "
                      "checks. Surface fingerprints change under remeshing. No continuous "
                      "contact, rendering, codec identity or service provenance is certified.")
    if include_support:
        from scripts.screen_workcell_bushing_support import compare as support_compare
        result["bushing_support"] = support_compare(blob, accel_xz=support_accel_xz)
    if include_colors:
        try:
            color = colors(name, blob)
            result["colors"] = dict(status="sampled", **{k: color[k] for k in
                ("missing_nodes", "added_nodes", "changed_points", "unassessed_nodes", "nodes")})
            if camera_result["status"] == "sampled":
                result["camera_colors"] = summarize_camera_colors(image["rows"], read_colors(raw), read_colors(blob))
        except (ValueError, KeyError) as exc:
            result["colors"] = dict(status="unresolved", reason=str(exc))
    if include_materials:
        try:
            material = compare_materials(name, blob)
            result["materials"] = {k: material[k] for k in
                ("missing_nodes", "added_nodes", "changed_nodes", "unassessed_nodes", "nodes")}
            pbr = compare_pbr(name, blob)
            result["pbr_factors"] = {k: pbr[k] for k in
                ("missing_nodes", "added_nodes", "changed_nodes", "unassessed_nodes", "nodes")}
        except (ValueError, KeyError) as exc:
            result["materials"] = dict(status="unresolved", reason=str(exc))
    return result


def control():
    from scripts.screen_complex_bushing_quantization import quantize
    name = "complex-workcell-002.glb"
    raw = source_bytes(name)
    candidate, shift = quantize(raw, 12)
    result = review(name, candidate)
    return dict(schema="daedalus.complex_workcell_review_control.v1", synthetic=True,
                source_sha256=result["source_sha256"], supplied_sha256=result["supplied_sha256"],
                maximum_vertex_shift_um=shift*1e6,
                missing_nodes=result["topology"]["missing_nodes"],
                changed_surface_count=len(result["topology"]["changed_surface_nodes"]),
                changed_bushing_topology_count=len(result["topology"]["changed_bushing_topology"]),
                unresolved_sections=len(result["ellipse"]["unresolved_sections"]),
                changed_ellipse_signs=sum(r["changed_sign"] for r in result["ellipse"]["summaries"]),
                camera=result["camera"], service_provenance_verified=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", choices=tuple(PINS), nargs="?")
    parser.add_argument("candidate", type=Path, nargs="?")
    parser.add_argument("--control", action="store_true")
    parser.add_argument("--colors", action="store_true")
    parser.add_argument("--materials", action="store_true")
    parser.add_argument("--support", action="store_true")
    parser.add_argument("--support-accel-xz", type=float, nargs=2, metavar=("AX", "AZ"),
                        help="Include quasi-static support screen at horizontal acceleration in m/s²")
    args = parser.parse_args()
    if (args.control and (args.source or args.candidate)) or (not args.control and not (args.source and args.candidate)):
        parser.error("Provide source and candidate, or --control")
    if args.control and (args.colors or args.materials or args.support or args.support_accel_xz is not None):
        parser.error("Optional reviews require a supplied GLB")
    print(json.dumps(control() if args.control else review(args.source, args.candidate.read_bytes(), args.colors, args.materials, args.support, args.support_accel_xz),
                     indent=2, allow_nan=False))
