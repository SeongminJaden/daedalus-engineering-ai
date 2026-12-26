"""Compare two pinned precision controls on the detailed workcell."""
import hashlib
import json

from scripts import select_complex_position_precision as selection
from scripts.compare_complex_camera_pair import source_bytes
from scripts.review_complex_workcell_return import review
from scripts.screen_complex_bushing_quantization import quantize

CONTROL = selection.ROOT / "complex-workcell-review-control-v1.json"
CONTROL_SHA = "df4393261b66961c9e37b830c5ccf6ccbd1af78fee882347e80bbc271831c26c"
SOURCE = "complex-workcell-002.glb"
BITS = (12, 14)
CAPS = dict(max_metric_delta_um=2., max_camera_depth_error_mm=.05)


def pinned_control():
    raw = CONTROL.read_bytes()
    if hashlib.sha256(raw).hexdigest() != CONTROL_SHA:
        raise ValueError("Changed integrated control")
    return json.loads(raw)


def score(row, metric, caps):
    camera = row["camera"]
    views = camera.get("views", {})
    expected = {"axial", "oblique", "reverse"}
    visibility_changed = any(any(k.split("_to_")[0] != k.split("_to_")[1]
                                 for k in v["transitions"]) for v in views.values())
    depth = max((v["max_paired_visible_depth_error_mm"] for v in views.values()
                 if v["max_paired_visible_depth_error_mm"] is not None), default=None)
    known = (not row["missing_nodes"] and row["unresolved_sections"] == 0
             and camera["status"] == "sampled" and set(views) == expected and depth is not None
             and metric["status"] != "unknown")
    failures = []
    if row["changed_bushing_topology_count"]:
        failures.append("bushing_topology")
    if row["changed_ellipse_signs"]:
        failures.append("ellipse_sign")
    if metric["max_metric_delta_um"] is not None and metric["max_metric_delta_um"] > caps["max_metric_delta_um"]:
        failures.append("ellipse_metric")
    if visibility_changed:
        failures.append("visibility")
    if depth is not None and depth > caps["max_camera_depth_error_mm"]:
        failures.append("camera_depth")
    return dict(status="unknown" if not known else "fail" if failures else "pass",
                failures=failures, max_camera_depth_error_mm=depth,
                max_metric_delta_um=metric["max_metric_delta_um"],
                changed_ellipse_signs=row["changed_ellipse_signs"],
                changed_bushing_topology_count=row["changed_bushing_topology_count"])


def summarize_review(result, shift):
    return dict(source_sha256=result["source_sha256"], supplied_sha256=result["supplied_sha256"],
                maximum_vertex_shift_um=shift*1e6, missing_nodes=result["topology"]["missing_nodes"],
                changed_bushing_topology_count=len(result["topology"]["changed_bushing_topology"]),
                unresolved_sections=len(result["ellipse"]["unresolved_sections"]),
                changed_ellipse_signs=sum(r["changed_sign"] for r in result["ellipse"]["summaries"]),
                camera=result["camera"])


def audit():
    evidence = selection.load()
    metrics = selection.select(evidence, CAPS["max_metric_delta_um"])["scores"][SOURCE]
    old = pinned_control()
    if old["source_sha256"] != selection.PINS[SOURCE] or old["supplied_sha256"] != metrics[12]["candidate_sha256"]:
        raise ValueError("Archived control does not match precision evidence")
    raw = source_bytes(SOURCE)
    candidate, shift = quantize(raw, 14)
    if hashlib.sha256(candidate).hexdigest() != metrics[14]["candidate_sha256"]:
        raise ValueError("Changed candidate")
    new = summarize_review(review(SOURCE, candidate), shift)
    rows = {12: score(old, metrics[12], CAPS), 14: score(new, metrics[14], CAPS)}
    return dict(schema="daedalus.workcell_precision_tradeoff.v1", source=SOURCE,
                source_sha256=selection.PINS[SOURCE], archived_control_sha256=CONTROL_SHA,
                precision_report_sha256=selection.REPORT_SHA, candidate_sha256=metrics[14]["candidate_sha256"],
                caps=CAPS, scores=rows, selected_bits=min((b for b,r in rows.items() if r["status"]=="pass"),
                                                        default=None),
                scope="Synthetic position rounding with sampled geometry and camera checks. "
                      "No codec, service result or continuous contact is measured.")


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
