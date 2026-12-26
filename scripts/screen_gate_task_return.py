"""Combine sampled clearance, visibility and topology screens for one gate return."""
import argparse
import json
import struct
from pathlib import Path

from scripts import review_workcell_gate_return as gate
from scripts import review_gate_camera_return as camera
from scripts import review_gate_connectivity as connectivity
from scripts import review_gate_surfaces as surfaces
from scripts.prepare_workcell_gate_transfer import build


def measure(candidate):
    motion = gate.measure(candidate)
    view = camera.measure(candidate)
    result = dict(schema="daedalus.gate_task_screen.v1", source_sha256=gate.SOURCE_SHA256,
                  output_sha256=gate.sha(candidate), status="unresolved", blockers=[],
                  scope="Local sampled gate task screen. No continuous collision, rendered visibility, "
                        "mesh contact, physical safety or service authenticity is established.")
    if motion["status"] != "measured" or view["status"] != "measured":
        result["blockers"].append("unsupported_motion_or_view")
        return result
    try:
        topology = connectivity.measure(candidate)
    except (ValueError, KeyError, IndexError, TypeError, AttributeError, OSError, struct.error):
        result["blockers"].append("unsupported_topology")
        return result
    try:
        surface = surfaces.measure(candidate)
    except (ValueError, KeyError, IndexError, TypeError, AttributeError, OSError, struct.error):
        result["blockers"].append("unsupported_surface")
        return result
    if surface["changed_nodes"]:
        result["blockers"].append("sampled_station_surface")
    if topology["missing_nodes"] or topology["changed_nodes"]:
        result["blockers"].append("station_topology")
    if motion["max_local_bounds_error_mm"] > camera.BOUNDS_SCREEN_MM:
        result["blockers"].append("local_bounds")
    worst = min(motion["rows"], key=lambda r:r["output_axis_gap_mm"])
    if motion["overlapping_samples"]:
        result["blockers"].append("sampled_gate_overlap")
    visible = [r for r in view["rows"] if r["view"] == "raised"]
    if any(r["newly_occluded"] for r in visible):
        result["blockers"].append("raised_view_new_occlusion")
    result.update(status="screen_failed" if result["blockers"] else "screen_passed",
                  clearance=dict(samples=len(motion["rows"]), overlapping=motion["overlapping_samples"],
                                 minimum_axis_gap_mm=worst["output_axis_gap_mm"], time_s=worst["time_s"]),
                  visibility=dict(view="raised", samples=len(visible),
                                  newly_occluded=sum(r["newly_occluded"] for r in visible)),
                  topology=dict(missing=topology["missing_nodes"], changed=topology["changed_nodes"]),
                  surface=dict(tolerance_mm=surface["tolerance_mm"], changed=surface["changed_nodes"],
                               max_sampled_mm=max(max(r["source_to_output_mm"],r["output_to_source_mm"])
                                                  for r in surface["nodes"].values())))
    return result


def review_web(receipt, candidate):
    gate.bind(receipt, candidate, "WEB")
    return dict(track="WEB", run_id=receipt["run_id"], service_provenance_verified=False,
                measurement=measure(candidate))


def review_app(bundle, receipt, cloud, candidate, plan_as_of):
    result = gate.review_app(bundle, receipt, cloud, candidate, plan_as_of)
    if result["status"] == "declared_bound":
        result["measurement"] = measure(candidate)
    return result


def controls():
    return dict(schema="daedalus.gate_task_controls.v1", synthetic=True,
                identity=measure(build("synchronized")), delayed=measure(build("late")),
                open_gate=measure(connectivity.damaged_control()), dented_gate=measure(surfaces.dented_control()))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("receipt", type=Path, nargs="?")
    p.add_argument("candidate", type=Path, nargs="?")
    p.add_argument("--bundle", type=Path)
    p.add_argument("--cloud", type=Path)
    p.add_argument("--plan-as-of")
    args = p.parse_args()
    if bool(args.receipt) != bool(args.candidate):
        p.error("Provide both receipt and candidate")
    if not args.receipt:
        result = controls()
    else:
        receipt, candidate = json.loads(args.receipt.read_bytes()), args.candidate.read_bytes()
        if receipt.get("track") == "APP":
            if not all((args.bundle, args.cloud, args.plan_as_of)):
                p.error("APP requires bundle, cloud and plan-as-of")
            result = review_app(json.loads(args.bundle.read_bytes()), receipt, args.cloud.read_bytes(),
                                candidate, args.plan_as_of)
        else:
            result = review_web(receipt, candidate)
    print(json.dumps(result, indent=2, allow_nan=False))
