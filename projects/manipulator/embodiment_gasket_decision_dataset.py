"""Package prospective decision outcomes with shared release groups and signed margins."""
import argparse
import json
from pathlib import Path
from . import embodiment_gasket_datum_transfer as experiment
from . import embodiment_cube_drive_dataset as historical

source = experiment.source
RESULT_SHA = "ce66c48f0050adfb15b04c3dbe808b7f1971087418d62fab70d99dc530a3001e"
HISTORY_SHA = "2354f7fdfbfced6869cc493c89028b1ca21262502822d22914322ab243c1ae6d"
ARCHIVE = experiment.ARCHIVE.with_name("embodiment-gasket-decision-dataset-v1.json")


def margin(limit, observed):
    return None if observed is None else limit-observed


def coverage(marks):
    states = ("passed","failed","abstained","blocked","ik_failed")
    if any(m["status"] not in states for m in marks):
        raise ValueError("Unknown leg status")
    return dict(required=len(marks), executed=sum(m["trace_sha256"] is not None for m in marks),
                **{s:sum(m["status"]==s for m in marks) for s in states})


def export():
    pin = source.radial.previous.pinned
    result = pin(experiment.ARCHIVE,RESULT_SHA)
    history = pin(historical.ARCHIVE,HISTORY_SHA)
    historical.validate(history)
    protocol = pin(experiment.PROTOCOL,result["protocol_sha256"])
    if (history["selector_sha256"]!=result["selection_source_sha256"] or
            history["selection_sha256"]!=result["selection_sha256"] or
            source.digest(result["task"]["goals_m"])!=result["task"]["task_sha256"]):
        raise ValueError("Prospective and historical sources disagree")
    development = [e for e in history["episodes"] if e["role"]=="reused_selection_development"]
    options, groups = {}, {}
    for part,case in result["task"]["cases"].items():
        prior, = [e for e in development if e["inputs"]["drive"]==part and e["inputs"]["policy"]=="adapted"]
        group = source.digest([part,case["start_sha256"],case["commissioning_traces"]])
        if (case["commissioning_traces"]!=prior["inputs"]["commissioning_traces"] or
                case["start_sha256"]!=prior["inputs"]["start_sha256"] or
                result["policy_sha256"]!=prior["inputs"]["policy_sha256"]):
            raise ValueError("Commissioning or policy mismatch")
        groups[group] = dict(drive=part,release_sha256=case["start_sha256"],traces=case["commissioning_traces"],
                             development_episode_ids=[e["id"] for e in development if e["inputs"]["drive"]==part])
        marks = []
        state = case["start_sha256"]
        for leg in case["modes"]["adapted"]["legs"]:
            out = leg["outcome"]
            run = out["run"] if out else None
            start = source.digest(leg["start"]) if leg["start"] is not None else None
            if start!=state:
                raise ValueError("Discontinuous achieved-state handoff")
            end = None
            if run:
                trace = run["trace"]
                if source.digest(trace)!=run["trace_sha256"] or {k:trace[0][k] for k in experiment.rail.STATE}!=leg["start"]:
                    raise ValueError("Execution or start mismatch")
                end = source.digest({k:trace[-1][k] for k in experiment.rail.STATE})
            marks.append(dict(goal_m=leg["goal_m"],deadline_s=leg["deadline_s"],start_state_sha256=start,
                              final_sample_state_sha256=end,status=leg["status"],trace_sha256=run["trace_sha256"] if run else None,
                              decision=out["decision"] if out else None,execution_key=out["execution_key"] if run else None,
                              physical_checks=run["checks"] if run else None,
                              requested_torque_nm=run["peak_requested_nm"] if run else None,
                              stress_pa=run["stress_pa"] if run else None,
                              tracking_error_m=run["terminal_error_m"] if run else None))
            state = end if leg["status"]=="passed" else None
        inputs = dict(drive=part,policy_sha256=result["policy_sha256"],arm_sha256=result["design_sha256"],
                      mass_kg=case["mass_kg"],rotor_inertia_kg_m2=case["rotor_inertia_kg_m2"],
                      commissioning_group=group,task_group=result["task"]["task_sha256"],protocol_sha256=result["protocol_sha256"])
        options[part+"/adapted"] = dict(id=source.digest(["gasket_episode.v1",inputs]),inputs=inputs,marks=marks,coverage=coverage(marks))
    scenarios = {}
    for previous in history["choices"]:
        name = previous["inputs"]["scenario"]
        obs = result["scenarios"][name]
        budgets = obs["budgets"]
        if previous["inputs"]["budgets"]!=budgets:
            raise ValueError("Constraint scenario changed")
        chosen_id = previous["outputs"]["chosen_development_episode"]
        chosen = None
        if chosen_id:
            e, = [e for e in development if e["id"]==chosen_id]
            chosen = e["inputs"]["drive"]+"/"+e["inputs"]["policy"]
        if chosen!=obs["sealed_candidate"]:
            raise ValueError("Development choice was replaced")
        scores = {}
        for key,episode in options.items():
            scores[key] = dict(episode_id=episode["id"],score=obs["all_observed_scores"][key],
                               mass_margin_kg=margin(budgets["mass_kg"],episode["inputs"]["mass_kg"]),
                               mark_margins=[dict(requested_torque_nm=margin(budgets["requested_torque_nm"],m["requested_torque_nm"]),
                                                  stress_pa=margin(budgets["stress_pa"],m["stress_pa"])) for m in episode["marks"]])
        if obs["selected_score"]!=(scores[chosen]["score"] if chosen else None):
            raise ValueError("Selection score mismatch")
        scenarios[name] = dict(budgets=budgets,development_decision_id=previous["id"],development_episode_id=chosen_id,
                               selected_evaluation_episode_id=options[chosen]["id"] if chosen else None,
                               selected_score=obs["selected_score"],options=scores)
    return dict(schema="daedalus.embodiment.gasket_decision_dataset.v1",result_sha256=RESULT_SHA,
                historical_dataset_sha256=HISTORY_SHA,selection_sha256=result["selection_sha256"],
                role=result["role"],training_permitted=False,hardware_measurements=None,
                task_group=result["task"]["task_sha256"],physical_limits=result["limits"],protocol=protocol,
                commissioning_groups=groups,episodes=options,decisions=scenarios)


def validate(data):
    if historical.encoded(data)!=historical.encoded(export()):
        raise ValueError("Dataset differs from pinned experiment or selection")
    marks = [m for e in data["episodes"].values() for m in e["marks"]]
    return dict(decisions=len(data["decisions"]),episodes=len(data["episodes"]),coverage=coverage(marks),
                unique_executions=len({m["execution_key"] for m in marks if m["execution_key"]}))


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--validate",type=Path)
    args = parser.parse_args()
    print(historical.encoded(validate(json.loads(args.validate.read_bytes())) if args.validate else export()),end="")
