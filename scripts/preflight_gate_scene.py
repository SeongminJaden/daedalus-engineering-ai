"""Preflight the complete synthetic gate scene without submitting it."""
import json

from scripts import compare_complex_workcell_connectivity as surfaces
from scripts import review_workcell_gate_return as gate
from scripts import screen_gate_task_return as task
from scripts import review_gate_label_texture as texture
from scripts import review_gate_hinge as hinge
from scripts.audit_app_input_limits import inspect_glb
from scripts.beta_input_index import web_sources
from scripts.prepare_animated_slide import parse, encode
from scripts.prepare_workcell_gate_transfer import build

STATION = set(("transfer-deck", "transfer-pivot", "transfer-gate", "transfer-pallet"))


def inspect(blob):
    if len(blob) > 256 * 1024 * 1024:
        raise ValueError("GLB exceeds local limit")
    doc, _ = parse(blob)
    if (doc.get("extensionsRequired") or len(doc.get("buffers", [])) != 1
            or any("uri" in item for item in doc["buffers"] + doc.get("images", []))):
        raise ValueError("External resources or required extensions are unsupported")
    return surfaces.inspect_blob(blob)


def static_rows(rows):
    return {n:r for n,r in rows.items() if n not in STATION}


def measure(candidate, reference):
    actual = inspect(candidate)
    comparison = surfaces.compare_rows(static_rows(reference), static_rows(actual))
    screen = task.measure(candidate)
    label = texture.measure(candidate)
    joint = hinge.measure(candidate)
    unchanged = not any(comparison.values())
    return dict(output_sha256=gate.sha(candidate), static_nodes=len(static_rows(reference)),
                static_comparison=comparison, static_scene_unchanged=unchanged,
                task_status=screen["status"], task_blockers=screen["blockers"], texture=label, hinge=joint,
                local_preflight_passed=unchanged and screen["status"] == "screen_passed" and label["passes"] and joint["passes"])


def shifted_control():
    doc, binary = parse(gate.source_blob())
    node, = [n for n in doc["nodes"] if n.get("name") == "plate"]
    if any(k in node for k in ("matrix", "translation", "rotation", "scale")):
        raise ValueError("Unexpected plate transform")
    node["translation"] = [.01, 0, 0]
    return encode(doc, binary)


def audit():
    source = gate.source_blob()
    reference = inspect(source)
    if len(reference) != 151 or not STATION.issubset(reference):
        raise ValueError("Changed source roster")
    history = web_sources()
    limits = inspect_glb(source)
    limits["image_dimensions"] = [list(d) for d in limits["image_dimensions"]]
    return dict(schema="daedalus.gate_scene_preflight.v2", synthetic=True,
                source_sha256=gate.sha(source), source_bytes=len(source), input=limits,
                archived_exact_jobs=sorted(job for job,sha in history.items() if sha == gate.sha(source)),
                controls=dict(identity=measure(source,reference), delayed=measure(build("late"),reference),
                              shifted_plate=measure(shifted_control(),reference),
                              blank_texture=measure(texture.blank_control(),reference),
                              shifted_uv=measure(texture.shifted_uv_control(),reference),
                              detached_hinge=measure(hinge.shifted_control(),reference),
                              shifted_hinge_assembly=measure(hinge.shifted_control(True),reference)),
                live_jobs_verified=False, live_quote=None, live_balance_verified=False,
                submission_authorized=False,
                scope="Local source controls and quantized static triangle fingerprints. "
                      "Remeshing can change fingerprints without damage. No service run, GPU fit or cost is measured.")


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
