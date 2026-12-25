"""Select a drive and sealed policy on complete faceplate evidence for explicit budgets."""
import json
import math

from . import embodiment_cube_faceplate_execution as replay

ARCHIVE = replay.ARCHIVE.with_name("embodiment-cube-drive-selection-v1.json")
SHA = "5b1a2e5148e71a11dde48b7b5cb42d43fa72b276c76f48853230e249374296f1"
SCENARIOS = {
    "registered": (1.30, 4., 100000.),
    "lighter_mass": (1.20, 4., 100000.),
    "lower_torque": (1.30, 3.50, 100000.),
    "lower_stress": (1.30, 4., 87000.),
    "twenty_percent_torque_reserve": (1.30, 3.20, 100000.),
}
GATES = {"completed","tracking","unclipped","stock","stress_pa","displacement_m"}


def summarize(task):
    records = {}
    executions = {}
    for drive, case in task["cases"].items():
        drive_keys = set()
        for mode, episode in case["modes"].items():
            marks = []
            if len(episode["legs"]) != len(task["goals_m"]):
                raise ValueError("Incomplete task roster")
            for i, leg in enumerate(episode["legs"]):
                if leg["goal_m"] != task["goals_m"][i]:
                    raise ValueError("Different target")
                status = leg["status"]
                outcome = leg["outcome"]
                run = outcome["run"] if outcome else None
                mark = dict(status=status, deadline_s=leg["deadline_s"], execution_key=None,
                            trace_sha256=None, peak_requested_nm=None, peak_stress_pa=None, physical_gates=None)
                if run is None and status == "passed":
                    raise ValueError("Success without execution")
                if run is not None:
                    if status not in ("passed","failed") or replay.source.digest(run["trace"]) != run["trace_sha256"]:
                        raise ValueError("Invalid executed evidence")
                    key = outcome["execution_key"]
                    identity = replay.source.digest([drive,leg["start"],leg["goal_m"],outcome["decision"]["command_m"]])
                    if key != identity or executions.setdefault(key,run["trace_sha256"]) != run["trace_sha256"]:
                        raise ValueError("Conflicting execution identity")
                    if set(run["checks"])!=GATES or (all(v is True for v in run["checks"].values()) != (status=="passed")):
                        raise ValueError("Gate and status disagree")
                    drive_keys.add(key)
                    mark.update(execution_key=key, trace_sha256=run["trace_sha256"],
                                peak_requested_nm=run.get("peak_requested_nm"), peak_stress_pa=run.get("stress_pa"),
                                physical_gates=run["checks"])
                marks.append(mark)
            records[drive+"/"+mode] = dict(drive=drive, mode=mode, mass_kg=case["mass_kg"], start_sha256=case["start_sha256"],
                                            commissioning_traces=case["commissioning_traces"], marks=marks)
        if len(drive_keys) != case["unique_executions"]:
            raise ValueError("Incorrect count of unique executions")
    return records, len(executions)


def screen(record, budgets):
    mass, torque, stress = budgets
    if not all(math.isfinite(b) and b>0 for b in budgets):
        raise ValueError("Expected positive finite limits")
    reasons = []
    unknown = []
    marks = record["marks"]
    if not marks:
        unknown.append("missing_required_marks")
    if record["mass_kg"] is None or not math.isfinite(record["mass_kg"]):
        unknown.append("mass")
    elif record["mass_kg"] > mass:
        reasons.append("mass")
    for i, mark in enumerate(marks,1):
        if mark["status"] != "passed":
            reasons.append(f"mark_{i}_{mark['status']}")
        for key, cap in (("peak_requested_nm",torque),("peak_stress_pa",stress)):
            value = mark[key]
            if value is None or not math.isfinite(value):
                unknown.append(f"mark_{i}_{key}")
            elif value>cap:
                reasons.append(f"mark_{i}_{key}")
    return dict(status="ineligible" if reasons else "unassessed" if unknown else "eligible",
                reasons=reasons,unassessed=unknown,required=len(marks),passed=sum(m["status"]=="passed" for m in marks))


def choose(records, budgets):
    scores = {name:screen(record,budgets) for name,record in records.items()}
    eligible = [name for name, score in scores.items() if score["status"]=="eligible"]
    chosen = min(eligible,key=lambda n:(records[n]["mass_kg"],records[n]["mode"]!="frozen",n),default=None)
    return dict(scores=scores,eligible=sorted(eligible),choice=chosen)


def audit():
    evidence = replay.source.radial.previous.pinned(replay.ARCHIVE,SHA)
    tasks = evidence["tasks"]
    if (tasks["faceplate"]["split"]!="reused_development" or tasks["tooling_balls"]["split"]!="predeclared_evaluation"
            or tasks["faceplate"]["task_sha256"]==tasks["tooling_balls"]["task_sha256"]):
        raise ValueError("Task split mismatch")
    dev, ndev = summarize(tasks["faceplate"])
    choices = {name:choose(dev, budgets) for name,budgets in SCENARIOS.items()}
    seal = replay.source.digest(choices)
    evaluation, neval = summarize(tasks["tooling_balls"])
    if set(dev)!=set(evaluation) or any(
        any(record[k]!=evaluation[name][k] for k in ("drive","mode","mass_kg","start_sha256","commissioning_traces"))
        for name,record in dev.items()):
        raise ValueError("Unmatched design, method or commissioning")
    outcomes = {}
    for name,choice in choices.items():
        candidate = choice["choice"]
        outcomes[name] = dict(candidate=candidate,score=screen(evaluation[candidate],SCENARIOS[name]) if candidate else None)
    return dict(schema="daedalus.cube_drive_selection.v1",source_sha256=SHA,design_sha256=evidence["design_sha256"],
                policy_sha256={"frozen":evidence["baseline_sha256"],"adapted":evidence["model_sha256"]},
                task_sha256={name:t["task_sha256"] for name,t in tasks.items()},payload_kg=evidence["payload_kg"],
                physical_limits=evidence["limits"],development=dev,previously_observed_evaluation=evaluation,
                unique_executions={"faceplate":ndev,"tooling_balls":neval},
                limits={k:dict(zip(("mass_kg","requested_torque_nm","stress_pa"),b)) for k,b in SCENARIOS.items()},
                choices=choices,development_choice_sha256=seal,frozen_choice_evaluation=outcomes)


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
