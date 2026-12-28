"""Trace-checked aggregate for two spring builds and every reachable fine tare reading."""
import argparse
import hashlib
import json
from pathlib import Path

from . import embodiment_annular_tare_fine as fine

w = fine.witness
PINS = {
    ("high_preload", "0.336"): "46b66db5dc11db26d5300d4c5d985bca2c89709987bfee363e4e5fc460ffd96b",
    ("high_preload", "0.338"): "964ffeab70e3756459bdbdd1f9e71df80eba7aa0e40f8b499f0e062179bad016",
    ("low_preload", "0.304"): "85c7d5b9f33162b433fd6a3868ab4a59becf25056cdc4f180f4e8157b6d06a04",
}
PHASES = ("first_index", "return", "second_index")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def audit(case, key, parent, control):
    name, estimate = key
    factors = [1.05, .95] if name == "high_preload" else [.95, 1.05]
    require((case["build"], case["estimate_nm"]) == key and case["factors"] == factors
            and case["start_sha256"] == parent["start_sha256"]
            and case["sources"] == (parent["sources"] | dict([fine.SOURCE])), "Changed case identity")
    state = control["first_index"]["start"]
    require(w.io.digest(state) == case["start_sha256"], "Changed initial state")
    result = case["result"]
    require(set(result["phases"]) == set(PHASES), "Incomplete route roster")
    runs = []
    phases = {}
    arc_samples = []
    for label in PHASES:
        phase = result["phases"][label]
        if state is None:
            require(phase == {"status": "blocked_predecessor", "runs": None}, "Unblocked suffix")
            phases[label] = phase
            continue
        require(phase["start"] == state, "Changed phase handoff")
        indexed = label != "return"
        rows = phase["segments"] if indexed else [phase]
        baseline = control[label]["segments"] if indexed else [control[label]]
        require(len(rows) == len(baseline), "Changed reference roster")
        phase_runs = []
        observations = []
        for row, ref in zip(rows, baseline):
            if state is None:
                require(row["status"] == "blocked_predecessor" and row["run"] is None and row["checks"] is None,
                        "Executed blocked segment")
                observations.append({"status": "blocked_predecessor"})
                continue
            run = row["run"]
            w.arc.arms.loaded.enc.comparison.verify_trace(run, state)
            ticks = 16 if indexed else 64
            require(run["ticks"] == ticks and run["trace"][-1]["tick"] <= ticks, "Changed clock")
            if run["checks"]["completed"]:
                require(run["source_reference_sha256"] == ref["run"]["source_reference_sha256"]
                        and run["trace"][-1]["tick"] == ticks, "Changed reference")
            checks = dict(row["checks"])
            require(set(checks) == w.arc.arms.loaded.choice.panel.GATES, "Changed physical gates")
            if indexed:
                require(row["knot"] == ref["knot"] and row["goal_m"] == ref["goal_m"]
                        and row["source_reference_sha256"] == ref["source_reference_sha256"], "Changed index target")
                distance = row["max_sampled_arc_m"]
                arc_samples.append(distance)
                checks["sampled_arc"] = distance <= parent["arc_cap_m"]
                require(checks["sampled_arc"] == row["sampled_arc_pass"], "Changed arc gate")
            state = w.repeat.returning.accounting.state(run["trace"][-1]) if all(checks.values()) else None
            if indexed:
                require(row["status"] == ("passed" if state is not None else "failed"), "Changed segment status")
            observations.append(dict(checks=checks, trace_sha256=run["trace_sha256"],
                                     reference_sha256=run["source_reference_sha256"]))
            phase_runs.append(run)
        runs.extend(phase_runs)
        phase_rms = w.repeat.rms(phase_runs)
        cumulative = w.repeat.rms(runs)
        require(phase_rms == phase["observed_phase_rms_nm"] and cumulative == phase["observed_cumulative_rms_nm"],
                "Incorrect archived motor RMS")
        if max(phase_rms[1], cumulative[1]) > parent["shoulder_rms_cap_nm"]:
            state = None
        status = "passed" if state is not None else "failed"
        require(phase["status"] == status, "Changed phase status")
        phases[label] = dict(status=status, runs=observations, phase_rms_nm=phase_rms, cumulative_rms_nm=cumulative)
    count = sum(run["trace"][-1]["tick"] for run in runs)
    rms = w.repeat.rms(runs) if count == 192 else None
    require(result["terminal"] == state and result["passed"] == (state is not None)
            and result["observed_ticks"] == count and result["six_second_rms_nm"] == rms, "Invalid route outcome")
    return dict(build=name, estimate_nm=estimate, factors=factors, phases=phases, passed=result["passed"],
                observed_ticks=count, six_second_rms_nm=rms, max_sampled_arc_m=max(arc_samples))


def report(checkpoint, expected_sha256, root=w.io.ROOT):
    parent = w.io.read(root, *fine.SOURCE)
    original = w.io.read(root, *fine.transfer.SOURCE)
    control = original["result"]["phases"]
    records = []
    roster = dict(PINS)
    roster[("low_preload", "0.306")] = expected_sha256
    for key, digest in roster.items():
        file = "annular-fine-" + "-".join(key) + ".json"
        if key in PINS:
            case = w.io.read(root, file, digest)
        else:
            data = checkpoint.read_bytes()
            require(hashlib.sha256(data).hexdigest() == digest, "Changed fourth checkpoint")
            case = json.loads(data)
        records.append(dict(checkpoint_sha256=digest, **audit(case, key, parent, control)))
    return dict(schema="daedalus.annular-tare-summary.v1", cases=records, design=parent["design"],
                sources=(parent["sources"] | dict([fine.SOURCE])), start_sha256=parent["start_sha256"],
                step_nm=str(fine.STEP), bias_range_nm=parent["bias_range_nm"], nominal_spring=parent["nominal_spring"],
                all_pass=all(r["passed"] for r in records), arc_cap_m=parent["arc_cap_m"],
                shoulder_rms_cap_nm=parent["shoulder_rms_cap_nm"], limits=parent["limits"], caps=parent["caps"],
                payload_kg=parent["payload_kg"], scope="Four reachable readings on two simulated builds with "
                "stationary calibration bias, one shared initial state, and sampled trajectory gates.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkpoint", type=Path)
    parser.add_argument("sha256")
    args = parser.parse_args()
    print(fine.encode(report(args.checkpoint, args.sha256)).decode(), end="")
