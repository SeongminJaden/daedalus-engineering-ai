"""Export or validate a source-bound synthetic sequence of static policy calls."""
import argparse
import json
from pathlib import Path

from . import embodiment_cartesian_arch_waypoints as waypoints
from .embodiment_demo import _unique_fields

family = waypoints.family
SOURCE = ("embodiment-cartesian-arch-waypoints-v1.json",
          "9bd31852d411e9df0a8b9ddb900740eabcd7041e20d36ed04c3db0e4894d689a")
EXAMPLE_RECORD = "45f2f115c55ab519e41e0bba5116c9ef48a7d252aa8d089f2c55f7c5036f1734"


def export(record_id, variant):
    load = family.base.retime.policy.segments.load
    traces = load(*SOURCE)
    origins = load(*waypoints.SOURCE)
    groups = [g for g in traces["groups"] if g["source_record_id"] == record_id]
    routes = [r for r in origins["references"] if r["record_id"] == record_id]
    if len(groups)!=1 or len(routes)!=1 or not isinstance(variant,str) or variant not in groups[0]["variants"]:
        raise ValueError("Unknown trajectory record or variant")
    group, route = groups[0], routes[0]
    if (traces["source_sha256"]!=waypoints.SOURCE[1] or route["task_id"]!=group["source_task_id"]
            or traces["design_sha256"]!=route["design_sha256"] or traces["checkpoint_sha256"]!=origins["checkpoint_sha256"]
            or route["split"]!="held_out"):
        raise ValueError("Inconsistent task, design, checkpoint or partition lineage")
    selected = group["variants"][variant]
    samples = [dict(knot=r["sample"],goal_m=r["goal_m"],observed_tool_m=r["observed_m"],
                    commanded_tool_m=r["command_m"],achieved_tool_m=r["achieved_m"],
                    retained_q_rad=r["retained_q_rad"],ik_success=r["ik"]["success"],goal_pass=r["passes"])
               for r in selected["rows"]]
    doc = dict(schema="daedalus.synthetic_arch_trace_demo.v1",source_kind="synthetic_frozen_policy_calls",
               permitted_use=["offline_static_evaluation"],split=route["split"],family_group="arch",
               source_task_id=route["task_id"],source_record_id=record_id,variant=variant,
               target_sha256=selected["target_sha256"],trace_rows_sha256=family.digest(selected["rows"]),
               source_files=dict([SOURCE,waypoints.SOURCE]),design_sha256=route["design_sha256"],
               checkpoint_sha256=traces["checkpoint_sha256"],checkpoint_file_sha256=traces["checkpoint_file_sha256"],
               frame="arm_base",units=dict(cartesian="m",joint="rad"),sample_axis="ordered_static_knot",
               negative_control=(variant=="unreachable_control"),samples=samples)
    return dict(**doc,content_sha256=family.digest(doc))


def ingest(path):
    def invalid_constant(token):
        raise ValueError(f"Nonfinite JSON value {token}")
    doc = json.loads(Path(path).read_bytes(),object_pairs_hook=_unique_fields,parse_constant=invalid_constant)
    if not isinstance(doc,dict):
        raise ValueError("Expected a trace demonstration object")
    expected = export(doc.get("source_record_id"),doc.get("variant"))
    # Compare canonical JSON digests including types (True must not compare equal to 1).
    if family.digest(doc)!=family.digest(expected):
        raise ValueError("Record does not match the pinned source projection")
    return doc


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cmds = cli.add_subparsers(dest="command",required=True)
    out = cmds.add_parser("export")
    out.add_argument("record_id")
    out.add_argument("variant")
    check = cmds.add_parser("validate")
    check.add_argument("path")
    args = cli.parse_args()
    if args.command=="export":
        print(json.dumps(export(args.record_id,args.variant),sort_keys=True,indent=2,allow_nan=False))
    else:
        doc = ingest(args.path)
        print(json.dumps(dict(content_sha256=doc["content_sha256"],split=doc["split"],samples=len(doc["samples"]))))


if __name__=="__main__":
    main()
