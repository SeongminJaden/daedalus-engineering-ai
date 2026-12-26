"""Combine task, stationary geometry and sampled mesh evidence for a gate return."""
import argparse
import json
from pathlib import Path
import struct

from scripts import compare_complex_workcell_connectivity as fingerprints
from scripts import preflight_gate_scene as scene
from scripts import review_gate_mesh_contacts as mesh
from scripts import review_workcell_gate_return as gate
from scripts import screen_gate_task_return as task


def classify(task_result, mesh_result, static):
    blockers, review = [], []
    if task_result.get("status") == "screen_failed":
        blockers.extend(task_result.get("blockers") or ["task_failed"])
    elif task_result.get("status") != "screen_passed":
        review.append("task_unresolved")
    if mesh_result.get("status") != "measured":
        review.append("mesh_unresolved")
    else:
        if mesh_result["unexpected_hit_pairs"]:
            blockers.append("unexpected_sampled_mesh_contact")
        if mesh_result["unknown_pairs"]:
            review.append("open_mesh_containment_unknown")
    for key in ("missing_nodes", "added_nodes", "changed_surface_nodes", "changed_bushing_topology"):
        if static[key]:
            review.append("stationary_" + key)
    return dict(status="screen_failed" if blockers else "review_required" if review else "screen_passed",
                blockers=blockers, review_items=review)


def measure(candidate):
    source = gate.source_blob()
    result = dict(schema="daedalus.gate_task_evidence.v1", source_sha256=gate.sha(source),
                  output_sha256=gate.sha(candidate),
                  scope="Local sampled task and mesh checks with stationary triangle fingerprints. "
                        "Fingerprint changes may be benign remeshing. A pass does not certify "
                        "continuous clearance, physical safety or service provenance.")
    try:
        reference = scene.static_rows(scene.inspect(source))
        supplied = scene.static_rows(scene.inspect(candidate))
        static = fingerprints.compare_rows(reference, supplied)
        task_result = task.measure(candidate)
        mesh_result = mesh.measure(candidate)
        result.update(static_nodes=len(reference), static_comparison=static,
                      task=task_result, mesh=mesh_result,
                      **classify(task_result, mesh_result, static))
    except (ValueError, KeyError, IndexError, TypeError, AttributeError, OSError, struct.error) as exc:
        result.update(status="review_required", blockers=[], review_items=["unsupported_input"], reason=str(exc))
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


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("receipt", type=Path, nargs="?")
    p.add_argument("candidate", type=Path, nargs="?")
    p.add_argument("--bundle", type=Path)
    p.add_argument("--cloud", type=Path)
    p.add_argument("--plan-as-of")
    args = p.parse_args()
    if not args.receipt and not args.candidate:
        result = dict(schema="daedalus.gate_task_evidence_controls.v1", synthetic=True,
                      identity=measure(gate.source_blob()), obstruction=measure(mesh.bounds.obstruction_control()))
    elif not args.receipt or not args.candidate:
        p.error("Provide both receipt and candidate")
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
