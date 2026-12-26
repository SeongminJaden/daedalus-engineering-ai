"""Review two manually supplied APP returns against their pinned source meshes."""
import argparse
import hashlib
import json
from pathlib import Path

from scripts.compare_complex_bore_return import compare
from scripts.compare_complex_tilt_return import compare as compare_tilt
from scripts.screen_complex_pin_ellipse import compare as compare_ellipse
from scripts.compare_complex_camera_pair import compare as compare_camera
from scripts.compare_complex_camera_pair import source_bytes
from scripts.compare_complex_bushing_colors import compare as compare_colors, colors
from scripts.screen_complex_camera_colors import summarize as summarize_camera_colors
from scripts.compare_complex_bushing_materials import compare as compare_materials
from scripts.compare_complex_pbr_factors import compare as compare_pbr
from scripts.compare_complex_workcell_connectivity import inspect_blob, compare_rows, WELD_M
from scripts.plan_app_workcell_pair import CASES, plan


def review(receipts, outputs, include_tilt=False, include_ellipse=False, include_camera=False,
           include_topology=False, include_colors=False, include_materials=False):
    validation = plan(receipts)
    if any(validation["declared_status"][name] != "completed" for name in CASES):
        raise ValueError("Two completed manual receipts are required")
    if set(outputs) != set(CASES):
        raise ValueError("One local output per source is required")
    by_source = {row["file"]: row for row in receipts}
    for name in CASES:
        if hashlib.sha256(outputs[name]).hexdigest() != by_source[name]["output_sha256"]:
            raise ValueError("Output does not match its receipt")
    cases = []
    for name in CASES:
        result = compare(outputs[name], name)
        cases.append(dict(file=name, source_sha256=result["source_sha256"],
                          output_sha256=result["candidate_sha256"],
                          run_id=by_source[name]["run_id"],
                          unresolved_nodes=result["unresolved_nodes"],
                          changed_decisions=result["changed_decisions"],
                          maximum_absolute_delta_um=result["maximum_absolute_delta_um"]))
        if include_tilt:
            tilt = compare_tilt(name, outputs[name])
            cases[-1]["tilt"] = dict(unresolved_sections=tilt["unresolved_sections"],
                                     summaries=tilt["summaries"])
        if include_ellipse:
            ellipse = compare_ellipse(name, outputs[name])
            cases[-1]["ellipse"] = dict(unresolved_sections=ellipse["unresolved_sections"],
                                        summaries=ellipse["summaries"])
        if include_camera:
            camera = compare_camera(name, outputs[name])
            cases[-1]["camera"] = dict(grid=camera["grid"], views=camera["views"], rows=camera["rows"])
        if include_colors:
            color = compare_colors(name, outputs[name])
            cases[-1]["colors"] = {k: color[k] for k in
                ("missing_nodes", "added_nodes", "changed_points", "unassessed_nodes", "nodes")}
        if include_camera and include_colors:
            cases[-1]["camera_colors"] = summarize_camera_colors(
                camera["rows"], colors(source_bytes(name)), colors(outputs[name]))
        if include_materials:
            material = compare_materials(name, outputs[name])
            cases[-1]["materials"] = {k: material[k] for k in
                ("missing_nodes", "added_nodes", "changed_nodes", "unassessed_nodes", "nodes")}
            pbr = compare_pbr(name, outputs[name])
            cases[-1]["pbr_factors"] = {k: pbr[k] for k in
                ("missing_nodes", "added_nodes", "changed_nodes", "unassessed_nodes", "nodes")}
        if include_topology:
            cases[-1]["topology"] = dict(weld_grid_m=WELD_M, **compare_rows(
                inspect_blob(source_bytes(name)), inspect_blob(outputs[name])))
    return dict(schema="daedalus.app_workcell_pair_review.v1",
                build=by_source[CASES[0]]["build"],
                settings_sha256=by_source[CASES[0]]["settings_sha256"],
                cases=cases, service_provenance_verified=False,
                scope="Local comparison of supplied returns to each source at sampled mid-plane "
                      "pin offsets and optional angular, camera, topology and color screens. "
                      "Receipt claims are not independently authenticated. "
                      "No full-depth fit, GPU performance or causal effect is established.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("receipts", type=Path)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("high_detail", type=Path)
    parser.add_argument("--tilt", action="store_true")
    parser.add_argument("--ellipse", action="store_true")
    parser.add_argument("--camera", action="store_true")
    parser.add_argument("--topology", action="store_true")
    parser.add_argument("--colors", action="store_true")
    parser.add_argument("--materials", action="store_true")
    args = parser.parse_args()
    print(json.dumps(review(json.loads(args.receipts.read_text()),
                            dict(zip(CASES, (args.baseline.read_bytes(),
                                             args.high_detail.read_bytes()), strict=True)),
                            args.tilt, args.ellipse, args.camera, args.topology, args.colors, args.materials),
                     indent=2, allow_nan=False))
