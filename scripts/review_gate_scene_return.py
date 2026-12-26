"""Review full-scene fidelity after binding a declared WEB or APP receipt."""
import argparse
import json
import struct
from pathlib import Path

from scripts import preflight_gate_scene as scene
from scripts import review_workcell_gate_return as gate


def measure(candidate):
    source = gate.source_blob()
    result = dict(schema="daedalus.gate_scene_return.v1", source_sha256=gate.sha(source),
                  output_sha256=gate.sha(candidate))
    try:
        result.update(status="measured", screen=scene.measure(candidate, scene.inspect(source)))
    except (ValueError, KeyError, IndexError, TypeError, AttributeError, OSError, struct.error) as exc:
        result.update(status="unresolved", reason=str(exc))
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
    source = gate.source_blob()
    results = {}
    for name, candidate in (("identity", source), ("blank_texture", scene.texture.blank_control()),
                            ("shifted_uv", scene.texture.shifted_uv_control())):
        receipt = dict(schema="daedalus.workcell_gate_receipt.v1", track="WEB", status="completed",
                       source_sha256=gate.sha(source), output_sha256=gate.sha(candidate),
                       settings_sha256=gate.sha(b"synthetic control"), run_id="synthetic-"+name,
                       build="synthetic control")
        results[name] = review_web(receipt, candidate)
    return dict(schema="daedalus.gate_scene_receipt_controls.v2", synthetic=True, controls=results)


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
