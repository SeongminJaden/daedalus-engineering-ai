"""Double goal spacing by repeating setpoints while preserving the 20 Hz feedback clock."""
import argparse
import hashlib
import json
from pathlib import Path

from . import embodiment_joint_demo_ik_servo as parent

PARENT_SHA = "d74c73aeecb2bb1f34b0dc87ac157f1def3271bb4b9d8ef3c6cc024408b8b02c"
TASK = dict(task_id="joint-servo-goals-two-clocks-001", kind="synthetic development experiment",
            permitted_use=["paired_duration_feedback_and_beam_evaluation"], duration_factors=[1, 2],
            exploratory_peak_root_stress_pa=100000., exploratory_peak_tip_displacement_m=.5e-6)


def expand(rows):
    grid = []
    for i, r in enumerate(rows):
        grid.append(dict(r, time_s=r["time_s"]*2))
        if i+1 < len(rows) and r["goal_m"] is not None and rows[i+1]["goal_m"] is not None:
            grid.append(dict(r, time_s=r["time_s"]*2+parent.source.DT))
    return grid


def summarize(run, source_rows, indices):
    deadlines = []
    for r, i in zip(source_rows, indices, strict=True):
        obs = run["rows"][i]
        if (r["goal_id"], r["row_id"], r["pair_id"]) != (obs["goal_id"], obs["row_id"], obs["pair_id"]):
            raise ValueError("Different scored goal or command identity")
        deadlines.append(dict(source_sample=r["sample"], source_time_s=r["time_s"], time_s=obs["time_s"],
                              goal_id=r["goal_id"], pair_id=r["pair_id"], row_id=r["row_id"], status=obs["status"],
                              rejected_joints=obs["rejected_joints"], achieved=obs["achieved"]))
    assessed = [r["achieved"] for r in deadlines if r["achieved"] is not None]
    stress, displacement = run["peak_root_stress_pa"], run["peak_tip_displacement_m"]
    return dict(initial=run["initial"], deadlines=deadlines, assessed_goals=len(assessed),
                goal_passes=sum(a["goal_pass"] for a in assessed), termination=run["termination"],
                final_valid_goal_error_m=run["final_valid_goal_error_m"], issued_commands=run["issued_commands"],
                clipped_commands=run["clipped_commands"], peak_applied_nm=run["peak_applied_nm"],
                peak_root_stress_pa=stress, peak_tip_displacement_m=displacement,
                illustrative_beam_screen=None if stress is None else
                stress<=TASK["exploratory_peak_root_stress_pa"] and displacement<=TASK["exploratory_peak_tip_displacement_m"])


def rows_digest(rows):
    return hashlib.sha256((json.dumps(rows,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()).hexdigest()


def load_reference(path):
    raw = Path(path).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=PARENT_SHA:
        raise ValueError("Matched-start servo source hash mismatch")
    return json.loads(raw)


def study(reference):
    if rows_digest(reference)!=PARENT_SHA:
        raise ValueError("Matched-start reference mismatch")
    static = parent.static.study()
    if rows_digest(static)!=reference["static_sha256"]:
        raise ValueError("Static source hash mismatch")
    out = dict(schema="daedalus.joint_demo_ik_duration.v1", task=TASK, task_sha256=parent.source._digest(TASK),
               source_sha256=PARENT_SHA, source_lineage=reference["source_lineage"], static_sha256=reference["static_sha256"],
               protocol={k: reference[k] for k in ("control_hz","plant_hz","kp","kd","torque_cap_nm",
                          "density_kg_m3","payload_kg","goal_tolerance_m")}, cases=[])
    for c, old, delta in zip(static["cases"], reference["cases"], (-.02,0.,.02), strict=True):
        arm = parent.source._changed_forearm_length(parent.source.build_arm(), delta)
        if parent.source._digest(arm.model_dump(mode="json"))!=c["design_sha256"] or old["design_sha256"]!=c["design_sha256"]:
            raise ValueError("Design mismatch")
        grid = expand(c["rows"])
        case = dict(design=c["design"], design_sha256=c["design_sha256"])
        for mode in ("copied","ik"):
            extended = parent.run(arm, grid, mode)
            base = old[mode]
            if extended["initial"]!=base["initial"] or extended["rows"][0]["command"]!=base["rows"][0]["command"]:
                raise ValueError("Different initial state or first feedback command")
            if base["rows"][1]["achieved"]:
                first = extended["rows"][1]["achieved"]
                if any(first[k]!=base["rows"][1]["achieved"][k] for k in ("q_rad","qd_rad_s")):
                    raise ValueError("First 50 ms plant states differ")
            case[mode] = dict(original=summarize(base,c["rows"],range(5)),
                              doubled=summarize(extended,c["rows"],(0,2,4,6,7)), doubled_control_ticks=extended["rows"])
        out["cases"].append(case)
    return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("matched_start_report", type=Path)
    args = parser.parse_args()
    print(json.dumps(study(load_reference(args.matched_start_report)),sort_keys=True,indent=2,allow_nan=False))
