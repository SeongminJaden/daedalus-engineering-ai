"""Export one prospective task with linked episodes, executions and sealed budget decisions."""
import argparse
import json
from pathlib import Path

from . import embodiment_locking_collar_transfer as experiment
from .embodiment_cube_drive_dataset import encoded

digest = experiment.source.digest
RESULT_SHA = "2996ff237c02ea1c83774bb4e87fd50f8cf497d465cbef3b214c30af8d77f4f8"
ARCHIVE = experiment.ARCHIVE.with_name("embodiment-locking-collar-dataset-v1.json")


def pack_episode(task_id, case, identity, executions):
    if identity != case["identity"] or identity["start_sha256"] != case["start_sha256"]:
        raise ValueError("Design or release differs from historical identity")
    episode_id = digest(["locking_collar_episode.v1", task_id, identity])
    expected = identity["start_sha256"]
    marks = []
    for leg in case["modes"]["adapted"]["legs"]:
        start = digest(leg["start"]) if leg["start"] is not None else None
        status, out = leg["status"], leg["outcome"]
        if start != expected or (status == "blocked") != (expected is None):
            raise ValueError("Discontinuous release or handoff")
        if (out is None) != (status == "blocked") or (out and out["status"] != status):
            raise ValueError("Inconsistent mark status")
        run = out["run"] if out else None
        if status not in ("passed", "failed", "blocked", "abstained", "excluded", "ik_failed"):
            raise ValueError("Unknown outcome")
        if (run is not None) != (status in ("passed", "failed")):
            raise ValueError("Executed status without matching run")
        execution_id = end = None
        if run is not None:
            trace = run["trace"]
            execution_id = digest([identity["drive"], leg["start"], leg["goal_m"], out["decision"]["command_m"]])
            if (execution_id != out["execution_key"] or execution_id in executions
                    or digest(trace) != run["trace_sha256"]
                    or {k: trace[0][k] for k in experiment.rail.STATE} != leg["start"]):
                raise ValueError("Duplicate or inconsistent execution")
            end = digest({k: trace[-1][k] for k in experiment.rail.STATE})
            executions[execution_id] = {k: run[k] for k in (
                "trace_sha256", "stock_sha256", "terminal_error_m", "peak_requested_nm", "stress_pa",
                "displacement_m", "min_gap_mm", "clipped_commands", "checks", "stop")}
        expected = end if status == "passed" else None
        marks.append(dict(goal_m=leg["goal_m"], deadline_s=leg["deadline_s"], status=status,
                          start_state_sha256=start, final_state_sha256=end, execution_id=execution_id,
                          request=out["request"] if out else None, policy_decision=out["decision"] if out else None,
                          exclusion_reason=out.get("reason") if out else None,
                          training_separation=out.get("training_separation") if out else None))
    return dict(id=episode_id, identity=identity, task_group=task_id, marks=marks)


def export():
    pin = experiment.source.radial.previous.pinned
    result = pin(experiment.ARCHIVE, RESULT_SHA)
    folds = pin(experiment.history.ARCHIVE, experiment.FOLDS_SHA)
    sealed = experiment.stable_choices(folds)
    protocol = result["protocol"]
    task = result["task"]
    task_id = digest(task["goals_m"])
    if (protocol != experiment.PROTOCOL or task_id != task["task_sha256"]
            or task["goals_m"] != protocol["goal_m"] or result["prior_family_hashes"] != folds["task_sha256"]
            or task_id in folds["task_sha256"].values() or set(sealed) != set(result["choices"])
            or digest([protocol, sealed]) != result["decision_seal_sha256"]):
        raise ValueError("Invalid prospective split or decision seal")
    records, count = experiment.focus.selection.summarize(task)
    episodes, executions, decisions = {}, {}, {}
    for part, case in task["cases"].items():
        key = part + "/adapted"
        episodes[key] = pack_episode(task_id, case, folds["candidates"][key], executions)
    if len(executions) != count or count != result["unique_executions"]:
        raise ValueError("Duplicate execution count")
    for name, choice in sealed.items():
        candidate, budgets = choice["candidate"], choice["budgets"]
        score = experiment.history.score(records[candidate], budgets, len(protocol["goal_m"])) if candidate else None
        if dict(choice, score=score) != result["choices"][name]:
            raise ValueError("Changed pre-evaluation choice or score")
        decisions[name] = dict(**choice, score=score, episode_id=episodes[candidate]["id"] if candidate else None,
                               fold_decision_sha256={k: v["decision_sha256"] for k, v in folds["scenarios"][name]["folds"].items()})
    return dict(schema="daedalus.embodiment.locking_collar_dataset.v1", result_sha256=RESULT_SHA,
                decision_seal_sha256=result["decision_seal_sha256"], exclusion_bank_sha256=result["exclusions_sha256"],
                selection_families=folds["task_sha256"], evaluation_group=task_id, protocol=protocol,
                training_permitted=False, hardware_measurements=None, limits=result["limits"],
                episodes=episodes, executions=executions, decisions=decisions)


def validate(data):
    if encoded(data) != encoded(export()):
        raise ValueError("Dataset differs from pinned task, executions or sealed choices")
    return dict(task_groups=1, episodes=len(data["episodes"]), executions=len(data["executions"]),
                decisions=len(data["decisions"]), choices_without_candidate=sum(
                    d["episode_id"] is None for d in data["decisions"].values()))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--validate", type=Path)
    args = parser.parse_args()
    print(encoded(validate(json.loads(args.validate.read_bytes())) if args.validate else export()), end="")
