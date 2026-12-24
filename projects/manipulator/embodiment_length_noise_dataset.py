"""Export or verify eight immutable synthetic evaluation rows, without running any model."""
import argparse
import hashlib
import json
from itertools import product
from pathlib import Path

SOURCES = dict(
    noise="98fb9a23ed753f6482b483fb7a23931c863d3ee8adea1bff77bdb9504b2baba0",
    clean="9932df6e4b7c2bf6e54f8f19b531edb06e90fd2904ad0a8e44437d3aab0e15eb",
    lengths="18adbc6e9d12328d7a7a7ddcc936626e45f9695ed68673e2fee7639ce3a8a8e0",
    task="ed50227ecd664babb50134827ae7b5eeaf92bb7b744eec66404bbc11823099e6")
SCHEMA = "daedalus.embodiment.length_noise_evaluation.v1"
SCOPE = dict(evidence="synthetic_simulation", role="evaluation_only", measured_data=False,
             policy_training_on_this_export=False, calibration_inputs="three_distinct_calibration_poses_only",
             calibration_check="separate_pose_excluded_from_fit", task_split="pilot_new_start_test")


def digest(value):
    raw=json.dumps(value,sort_keys=True,separators=(",",":"),allow_nan=False).encode()
    return hashlib.sha256(raw).hexdigest()


def read(path, key):
    raw=Path(path).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=SOURCES[key]:
        raise ValueError(f"Wrong source bytes for {key}")
    return json.loads(raw)


def outcome(case):
    run=case["run"]
    if run is None:
        return dict(status=case["status"],summary=None,run_sha256=None)
    rigid,beam=run["rigid"],run["beam"]
    return dict(status=case["status"],run_sha256=digest(run),summary=dict(
        completed=rigid["completed"],stop=rigid["stop"],terminal_error_m=rigid["terminal_task_error_m"],
        clipped_updates=rigid["clipped_commands"],checks=beam["checks"],
        peak_applied_nm=max((abs(t) for state in rigid["trace"] if state["command"]
                             for t in state["command"]["applied_nm"]),default=None),
        peak_stress_pa=beam["peaks"]["stress_pa"]["stress_pa"] if beam["peaks"]["stress_pa"] else None,
        peak_tip_displacement_m=beam["peaks"]["displacement_m"]["displacement_m"] if beam["peaks"]["displacement_m"] else None,
        controller_trace_sha256=digest(rigid["trace"]),beam_samples_sha256=digest(beam["samples"])))


def roster(rows):
    keys=[(r["actual_offset_m"],r["noise_sign"],r["goal_index"]) for r in rows]
    if len(keys)!=8 or set(keys)!=set(product((-.0005,.0005),(-1,1),(0,1))):
        raise ValueError("Duplicate, missing or unexpected evaluation key")


def export(noise_path,clean_path,lengths_path,task_path):
    noise,clean,lengths,task=[read(p,k) for p,k in zip(
        (noise_path,clean_path,lengths_path,task_path),SOURCES,strict=True)]
    policy=noise["frozen_policy_sha256"]
    protocol=noise["protocol"]
    if (noise["source_sha256"]!=SOURCES["clean"] or policy!=clean["frozen_policy_sha256"] or
            policy!=lengths["model_sha256"] or protocol!=clean["protocol"] or
            protocol["seed_q_rad"]!=task["task"]["seed_q_rad"] or digest(task["task"])!=task["task_sha256"] or
            task["task"]["split"]!=SCOPE["task_split"] or lengths["transfer_sha256"]!=SOURCES["task"]):
        raise ValueError("Incompatible task, policy or geometry lineage")
    clean_by_offset={r["actual_offset_m"]:(j,r) for j,r in enumerate(clean["rows"])}
    geometry={r["offset_m"]:r for r in lengths["rows"]}
    rows=[]
    for i,r in enumerate(noise["rows"]):
        offset=r["actual_offset_m"]
        k,cleanrow=clean_by_offset[offset]
        geom=geometry[offset]
        if r["actual_plant_sha256"]!=geom["execution_design_sha256"] or r["actual_plant_sha256"]!=cleanrow["actual_design_sha256"]:
            raise ValueError("Plant identity mismatch")
        for j,c in enumerate(r["cases"]):
            gi=c["index"]
            other=cleanrow["cases"][j]
            original=geom["cases"][gi]
            if (c["goal_m"]!=task["task"]["goals_m"][gi] or gi!=other["index"] or
                    c["request_sha256"]!=other["request_sha256"] or c["gate"]!=other["gate"] or
                    c["request_sha256"]!=original["request"]["request_sha256"] or c["gate"]!=original["gate"]):
                raise ValueError("Unpaired goal, request or command")
            # Group every perturbation and both goals of this authored task together for splitting.
            group=task["task_sha256"]
            fitobs=digest(r["observations"])
            identifier=digest([SCHEMA,group,offset,r["sign"],gi])
            ctrl=other["nominal_control"]
            rows.append(dict(row_id=identifier,split_group_sha256=group,actual_offset_m=offset,
                noise_sign=r["sign"],goal_index=gi,goal_m=c["goal_m"],goal_id=digest([group,gi,c["goal_m"]]),source_pointer=f"/rows/{i}/cases/{j}",
                actual_plant_sha256=r["actual_plant_sha256"],forearm=geom["section"],
                frozen_policy_sha256=policy,estimated_model_sha256=r["estimated_design_sha256"],
                calibration_fit=r["fit"],fit_observations_sha256=fitobs,
                clean_check_residual_m=r["clean_check_residual_m"],noisy_check_residual_m=r["noisy_check_residual_m"],
                request_sha256=c["request_sha256"],command_m=c["gate"]["command_m"],gate=c["gate"],
                outcome=outcome(c),clean_control=dict(source="clean",pointer=f"/rows/{k}/cases/{j}",
                    status=other["status"],terminal_error_m=c["noiseless_error_m"],run_sha256=digest(other["run"]) if other["run"] else None),
                nominal_control=dict(source="clean",pointer=f"/rows/{k}/cases/{j}/nominal_control",
                    status=ctrl["status"],terminal_error_m=ctrl["terminal_error_m"],run_sha256=ctrl["run_sha256"])))
    roster(rows)
    # The inherited protocol contains an older goal hash and generic split string.
    # Take the evaluation split and actual goal roster from the pinned task definition.
    return dict(schema=SCHEMA,scope=SCOPE,sources=SOURCES,task_sha256=task["task_sha256"],task=task["task"],
                training_file_sha256=protocol["training_file_sha256"],base_checkpoint=task["baseline_contract"]["checkpoint_sha256"],
                clocks_and_limits={k:protocol[k] for k in ("controller_hz","plant_hz","goal_limit_m","stress_limit_pa",
                    "tip_displacement_limit_m","cap_nm","payload_kg")},duration_s=noise["duration_s"],
                noise_vectors_m=noise["fit_noise_m"],check_noise_m=noise["check_noise_m"],rows=rows)


def validate(candidate, expected):
    if candidate.get("scope")!=SCOPE or candidate.get("schema")!=SCHEMA:
        raise ValueError("Unsupported schema, evidence or split-use claim")
    if candidate.get("sources")!=SOURCES or not candidate.get("task_sha256"):
        raise ValueError("Missing or mismatched source provenance")
    roster(candidate.get("rows",[]))
    if digest(candidate)!=digest(expected):
        raise ValueError("Dataset differs from pinned source reconstruction")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for source in SOURCES:
        parser.add_argument(source)
    parser.add_argument("--verify",metavar="EXPORTED_JSON")
    args=parser.parse_args()
    result=export(*(getattr(args,k) for k in SOURCES))
    if args.verify:
        validate(json.loads(Path(args.verify).read_bytes()),result)
        print("Verified 8 source-matched evaluation rows.")
    else:
        print(json.dumps(result,sort_keys=True,indent=2,allow_nan=False))
