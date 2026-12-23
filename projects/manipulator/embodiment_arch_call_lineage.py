"""Validate one saved frozen-clone call against its synthetic arch demo and training split."""
import argparse
import hashlib
import json
from pathlib import Path

from . import embodiment_arch_trace_demo as demo
from . import embodiment_frozen_clone_adapter as clone
from .embodiment_demo import _unique_fields

DEFAULT_CALL = clone.ROOT / "embodiment-frozen-clone-adapter-v1.json"
DEFAULT_DEMO = clone.ROOT / "embodiment-arch-trace-demo-v1.json"


def audit(call_path=DEFAULT_CALL, demo_path=DEFAULT_DEMO):
    raw = Path(call_path).read_bytes()
    call = json.loads(raw, object_pairs_hook=_unique_fields)
    trace = demo.ingest(demo_path)
    demo_bytes = Path(demo_path).read_bytes()
    digest = clone.bc._digest
    if digest(json.loads(demo_bytes, object_pairs_hook=_unique_fields)) != digest(trace):
        raise ValueError("Demo changed during validation")
    spec = clone.contract()
    if (trace["checkpoint_sha256"] != spec["checkpoint_sha256"]
            or trace["checkpoint_file_sha256"] != spec["checkpoint_file_sha256"]):
        raise ValueError("Demo cites a different checkpoint")
    checkpoint = json.loads((clone.ROOT / clone.bc.CHECKPOINT).read_bytes())
    training_raw = (clone.ROOT / clone.bc.TRAIN).read_bytes()
    training = json.loads(training_raw, object_pairs_hook=_unique_fields)
    clone.bc.verify(checkpoint)
    clone.bc.verify(training)
    if checkpoint["content_sha256"] != spec["checkpoint_sha256"] or checkpoint["train_sha256"] != training["content_sha256"]:
        raise ValueError("Training source differs from checkpoint")
    tasks = [ep["task"] for ep in training["episodes"]]
    families = sorted({t["family"] for t in tasks})
    if (not tasks or any(t["split"] != "train" for t in tasks) or trace["family_group"] in families
            or trace["split"] != "held_out" or trace["family_group"] not in clone.bc.FAMILIES["held_out"]):
        raise ValueError("Training and held-out evaluation partitions disagree")
    knot = call.get("knot") if isinstance(call,dict) else None
    sites = [s for s in trace["samples"] if s["knot"] == knot]
    if type(knot) is not int or len(sites) != 1:
        raise ValueError("Missing or unknown source knot")
    sample = sites[0]
    request = clone.make_request(sample["observed_tool_m"], sample["goal_m"])
    response = clone.infer(request)
    expected = dict(contract=spec, knot=knot, request=request, response=response,
                    source_ik_success=sample["ik_success"], source_split=trace["split"],
                    synthetic_source_sha256=trace["content_sha256"])
    if digest(call) != digest(expected) or response["command_target_xyz_m"] != sample["commanded_tool_m"]:
        raise ValueError("Saved call differs from its declared demo, knot, split or checkpoint")
    return dict(schema="daedalus.arch_call_lineage.v1", call_file_sha256=hashlib.sha256(raw).hexdigest(),
                demo_file_sha256=hashlib.sha256(demo_bytes).hexdigest(), demo_content_sha256=trace["content_sha256"],
                source_task_id=trace["source_task_id"], source_record_id=trace["source_record_id"],
                family_group=trace["family_group"], split=trace["split"], permitted_use=trace["permitted_use"],
                design_sha256=trace["design_sha256"], checkpoint_sha256=spec["checkpoint_sha256"],
                checkpoint_file_sha256=spec["checkpoint_file_sha256"], training_sha256=training["content_sha256"],
                training_file_sha256=hashlib.sha256(training_raw).hexdigest(), training_families=families,
                source_files=trace["source_files"], knot=knot, ik_success=sample["ik_success"],
                goal_pass=sample["goal_pass"], request_sha256=request["request_sha256"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--call", type=Path, default=DEFAULT_CALL)
    parser.add_argument("--demo", type=Path, default=DEFAULT_DEMO)
    parser.add_argument("--output", type=Path, help="Write the receipt to this file; defaults to stdout")
    args = parser.parse_args()
    receipt = json.dumps(audit(args.call, args.demo), sort_keys=True, indent=2, allow_nan=False)
    if args.output is None:
        print(receipt)
    else:
        args.output.write_bytes((receipt + "\n").encode("utf-8"))
