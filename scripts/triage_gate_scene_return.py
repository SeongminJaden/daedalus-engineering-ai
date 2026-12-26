"""Triage declared gate-scene returns using independent local fidelity checks."""
import argparse
import json
import struct
from pathlib import Path

from scripts import preflight_gate_scene as scene
from scripts import review_workcell_gate_return as gate
from scripts import sample_gate_tag_surface as surface


def classify(screen, tag):
    if screen["hinge"]["status"] != "measured":
        return "unresolved_hinge"
    if not screen["hinge"]["passes"]:
        return "hinge_review"
    if screen["task_status"] == "unresolved":
        return "unresolved_task"
    if screen["task_status"] != "screen_passed":
        return "task_review"
    comparison = screen["static_comparison"]
    if (comparison["missing_nodes"] or comparison["added_nodes"] or comparison["changed_bushing_topology"]
            or set(comparison["changed_surface_nodes"]) - {scene.texture.NODE}):
        return "geometry_review"
    if tag["status"] != "measured":
        return "unresolved_appearance"
    if not tag["passes"]:
        return "appearance_review"
    if not screen["local_preflight_passed"]:
        return "remesh_review"
    return "screen_passed"


def measure(candidate):
    source = gate.source_blob()
    result = dict(schema="daedalus.gate_scene_triage.v1", source_sha256=gate.sha(source),
                  output_sha256=gate.sha(candidate), automatic_approval=False)
    try:
        screen = scene.measure(candidate, scene.inspect(source))
        tag = surface.measure(candidate)
        result.update(status=classify(screen, tag), strict_preflight_passed=screen["local_preflight_passed"],
                      static_comparison=screen["static_comparison"], task_status=screen["task_status"],
                      hinge_passed=screen["hinge"]["passes"], tag_surface=tag)
    except (ValueError, KeyError, IndexError, TypeError, AttributeError, OSError, struct.error) as exc:
        result.update(status="unresolved", reason=str(exc))
    result["scope"] = ("Local triage only. Remeshing requires review of geometry outside the sampled tag. "
                       "No service provenance, continuous clearance or rendered quality is established.")
    return result


def review_web(receipt, candidate):
    gate.bind(receipt,candidate,"WEB")
    return dict(track="WEB",run_id=receipt["run_id"],service_provenance_verified=False,measurement=measure(candidate))


def review_app(bundle, receipt, cloud, candidate, plan_as_of):
    result = gate.review_app(bundle,receipt,cloud,candidate,plan_as_of)
    if result["status"] == "declared_bound":
        result["measurement"] = measure(candidate)
    return result


def controls():
    return dict(schema="daedalus.gate_scene_triage_controls.v1",synthetic=True,controls={
        name:measure(blob) for name,blob in (
            ("identity",gate.source_blob()), ("subdivided_tag",surface.subdivided_control()),
            ("blank_tag",scene.texture.blank_control()), ("shifted_uv",scene.texture.shifted_uv_control()),
            ("detached_hinge",scene.hinge.shifted_control()), ("shifted_plate",scene.shifted_control()),
            ("delayed_gate",scene.build("late")))})


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("receipt",type=Path,nargs="?")
    p.add_argument("candidate",type=Path,nargs="?")
    p.add_argument("--bundle",type=Path)
    p.add_argument("--cloud",type=Path)
    p.add_argument("--plan-as-of")
    args = p.parse_args()
    if bool(args.receipt) != bool(args.candidate):
        p.error("Provide both receipt and candidate")
    if not args.receipt:
        result = controls()
    else:
        receipt,candidate = json.loads(args.receipt.read_bytes()),args.candidate.read_bytes()
        if receipt.get("track") == "APP":
            if not all((args.bundle,args.cloud,args.plan_as_of)):
                p.error("APP requires bundle, cloud and plan-as-of")
            result = review_app(json.loads(args.bundle.read_bytes()),receipt,args.cloud.read_bytes(),candidate,args.plan_as_of)
        else:
            result = review_web(receipt,candidate)
    print(json.dumps(result,indent=2,allow_nan=False))
