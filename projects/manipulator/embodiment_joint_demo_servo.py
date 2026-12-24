"""Paired 50 ms joint-setpoint servo and instantaneous forearm beam assessment."""
import argparse
import hashlib
import json
import math
import tempfile
from pathlib import Path

import numpy as np

from . import embodiment_demo_handoff_reference_feedback as feedback
from . import embodiment_demo_pose_beam as beam
from .embodiment_joint_demo import SCHEMA, _changed_forearm_length, _digest, build_arm, evaluate
from .embodiment_joint_demo_endpoints import audit

USE = "paired_servo_and_beam_simulation"
DT = feedback.demand.DT
GOAL_TOL_M = .001


def fixture():
    arm = build_arm()
    positions = [[.08, -.12, .16, 0., .04, 0.],
                 [.081, -.119, .159, 0., .04, 0.],
                 [.082, -.118, .158, 0., .04, 0.],
                 [.082, -.118, .158, 0., .04, 0.],
                 [.082, -.118, 4., 0., .04, 0.]]
    doc = dict(schema=SCHEMA, demo_id="synthetic-joint-servo-001", split="development",
               units=dict(position="rad", time="s"), joint_names=[j.name for j in arm.actuated_joints()],
               reference_design_sha256=_digest(arm.model_dump(mode="json")),
               provenance=dict(kind="synthetic", creator="Daedalus Engineering AI",
                               source="Original five-command step-and-hold test",
                               permission_basis="Project-authored servo/beam simulation fixture"),
               permitted_use=["paired_kinematic_replay", USE],
               samples=[dict(t=i*DT, q=q) for i, q in enumerate(positions)])
    return dict(doc, content_sha256=_digest(doc))


def study(receipt):
    source = audit(receipt)
    report = dict(schema="daedalus.joint_demo_servo.v1", lineage=source["lineage"],
                  replay_receipt_sha256=source["replay_receipt_sha256"], cases=[])
    if receipt["status"] != "evaluated" or USE not in receipt["permitted_use"]:
        return dict(report, status="unassessed", reason=receipt.get("reason", "Simulation permission absent"))
    samples = source["samples"]
    if len(samples) > 8:
        return dict(report, status="unassessed", reason="Pilot limited to eight recorded samples")
    if any(not math.isclose(s["time_s"], i*DT, abs_tol=1e-12, rel_tol=0) for i,s in enumerate(samples)):
        return dict(report, status="unassessed", reason="Requires uniform 50 ms timestamps starting at zero")
    report.update(status="evaluated", goal_tolerance_m=GOAL_TOL_M, payload_kg=0., density_kg_m3=2700.,
                  plant_hz=round(feedback.SUBSTEPS/DT), controller_hz=round(1/DT),
                  kp=feedback.servo.KP, kd=feedback.servo.KD, cap_nm=feedback.servo.dynamics.LIMIT_NM)
    for name, change in (("short", -.02), ("nominal", 0.), ("long", .02)):
        arm = _changed_forearm_length(build_arm(), change)
        design_id = _digest(arm.model_dump(mode="json"))
        props = beam.section(arm)
        elbow = [j.name for j in arm.actuated_joints()].index("j3_elbow")
        refs, goals, records = [], [], []
        for s in samples:
            row = s["design_rows"][name]
            goal = s["design_rows"]["nominal"]["tcp_position_m"]
            if row["design_sha256"] != design_id:
                raise ValueError("Changed assembly identity")
            record = dict(pair_id=row["pair_id"], row_id=row["row_id"], sample=row["sample"],
                          time_s=row["time_s"], source_status=row["status"], q_command_rad=row["q_rad"],
                          rejected_joints=row["rejected_joints"], goal_m=goal, result=None)
            records.append(record)
            if row["status"] != "projected" or goal is None:
                record["status"] = "rejected_command"
            elif len(refs) != row["sample"]:
                record["status"] = "blocked_by_prior_rejection"
            else:
                record["status"] = "pending"
                refs.append(dict(tick=row["sample"], time_s=row["time_s"], q_rad=row["q_rad"],
                                 qd_rad_s=[0.]*6, qdd_rad_s2=[0.]*6))
                goals.append(goal)
        failure = None
        if len(refs) >= 2:
            run = feedback.run(arm, arm, refs, goals)
            failure = run["failure"]
            for observed in run["rows"]:
                record = records[observed["tick"]]
                command = observed["command"]
                demand = None
                if command:
                    q, v, tau = map(np.asarray, (observed["q_rad"], observed["qd_rad_s"], command["applied_nm"]))
                    a = feedback.servo.forward_dynamics(arm, q, v, tau, 2700.)
                    demand = beam.response(arm, props, (q,v,a), 0., tau, elbow)
                record.update(status="sampled", result=dict(**observed, beam_command_right=demand,
                              goal_pass=observed["task_error_m"] <= GOAL_TOL_M))
        for record in records:
            if record["status"] == "pending":
                record["status"] = "blocked_by_plant_stop" if failure else "insufficient_valid_prefix"
        measured = [r["result"] for r in records if r["status"] == "sampled"]
        commands = [r for r in measured if r["command"]]
        summary = dict(sampled_knots=len(measured), goal_passes=sum(r["goal_pass"] for r in measured),
                       held_commands=len(commands), clipped_commands=sum(r["command"]["clipped"] for r in commands),
                       peak_applied_nm=max((max(map(abs, r["command"]["applied_nm"])) for r in commands), default=None),
                       peak_root_stress_pa=max((r["beam_command_right"]["peak_stress_pa"] for r in commands), default=None),
                       peak_tip_displacement_m=max((r["beam_command_right"]["tip_displacement_m"] for r in commands), default=None),
                       material_allowable_pa=None, structural_qualification=None)
        report["cases"].append(dict(design=name, design_sha256=design_id, section=props,
                                    records=records, plant_stop=failure, summary=summary))
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path)
    parser.add_argument("--source-sha256")
    parser.add_argument("--expect-split")
    args = parser.parse_args()
    if args.input:
        if not args.source_sha256 or not args.expect_split:
            parser.error("Supply source hash and expected split with --input")
        report = study(evaluate(args.input, args.source_sha256, args.expect_split))
    else:
        if args.source_sha256 or args.expect_split:
            parser.error("Source options require --input")
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "fixture.json"
            raw = json.dumps(fixture(), sort_keys=True, indent=2).encode()
            p.write_bytes(raw)
            report = study(evaluate(p, hashlib.sha256(raw).hexdigest(), "development"))
    print(json.dumps(report, sort_keys=True, indent=2, allow_nan=False))
    return int(report["status"] != "evaluated")


if __name__ == "__main__":
    raise SystemExit(main())
