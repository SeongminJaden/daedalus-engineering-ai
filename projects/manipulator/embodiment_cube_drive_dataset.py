"""Export and validate paired synthetic drive-policy episode and selection records."""
import argparse
import json
from pathlib import Path

from . import embodiment_cube_drive_selection as selection

source = selection.replay.source
ARCHIVE = selection.ARCHIVE.with_name("embodiment-cube-drive-dataset-v1.json")
SHA = "371cec4824c9a6bad5c294712b300bc6e0949f3ee27ebbfc28acf56e7cee8a1b"
TASKS = (("faceplate", "development", "reused_selection_development"),
         ("tooling_balls", "previously_observed_evaluation", "previously_observed_evaluation"))


def encoded(data):
    return json.dumps(data, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n"


def export():
    pin = source.radial.previous.pinned
    decision = pin(selection.ARCHIVE, SHA)
    execution = pin(selection.replay.ARCHIVE, decision["source_sha256"])
    if (decision["development_choice_sha256"] != source.digest(decision["choices"]) or
            decision["design_sha256"] != execution["design_sha256"] or
            decision["policy_sha256"] != {"adapted":execution["model_sha256"], "frozen":execution["baseline_sha256"]}):
        raise ValueError("Selection or execution lineage mismatch")
    episodes, choices = [], []
    refs = {}
    for task, key, role in TASKS:
        trace_task = execution["tasks"][task]
        if source.digest(trace_task["goals_m"]) != decision["task_sha256"][task]:
            raise ValueError("Task goal identity mismatch")
        for candidate, record in sorted(decision[key].items()):
            drive, mode = record["drive"], record["mode"]
            raw = trace_task["cases"][drive]
            first = raw["modes"][mode]["legs"][0]["start"]
            if source.digest(first) != record["start_sha256"]:
                raise ValueError("Commissioning release mismatch")
            inputs = dict(task=task, task_sha256=decision["task_sha256"][task], goals_m=trace_task["goals_m"],
                          drive=drive, rotor_inertia_kg_m2=raw["rotor_inertia_kg_m2"], mass_kg=record["mass_kg"],
                          arm_sha256=decision["design_sha256"], policy=mode, policy_sha256=decision["policy_sha256"][mode],
                          start=first, start_sha256=record["start_sha256"], commissioning_traces=record["commissioning_traces"],
                          payload_kg=decision["payload_kg"], deadlines_s=execution["deadlines_s"],
                          control_hz=execution["control_hz"], plant_hz=execution["plant_hz"],
                          physical_limits=decision["physical_limits"])
            row_id = source.digest(["cube_drive_dataset.episode.v1",inputs])
            refs[task,candidate] = row_id
            episodes.append(dict(id=row_id,role=role,group_sha256=inputs["task_sha256"],inputs=inputs,
                                 outputs=dict(marks=record["marks"]),source_pointer=[key,candidate]))
    for scenario, choice in sorted(decision["choices"].items()):
        candidate = choice["choice"]
        evaluated = decision["frozen_choice_evaluation"][scenario]
        if evaluated["candidate"] != candidate:
            raise ValueError("Evaluation substituted a candidate")
        options = [dict(episode_id=refs["faceplate",name],score=score)
                   for name,score in sorted(choice["scores"].items())]
        inputs = dict(scenario=scenario,budgets=decision["limits"][scenario],
                      development_episode_ids=[o["episode_id"] for o in options])
        chosen = refs["faceplate",candidate] if candidate else None
        transfer = refs["tooling_balls",candidate] if candidate else None
        choices.append(dict(id=source.digest(["cube_drive_dataset.choice.v1",inputs]),inputs=inputs,
                            outputs=dict(options=options,chosen_development_episode=chosen,
                                         evaluation_episode=transfer,evaluation_score=evaluated["score"]),
                            source_pointer=["choices",scenario]))
    return dict(schema="daedalus.embodiment.cube_drive_dataset.v1",selector_sha256=SHA,
                execution_sha256=decision["source_sha256"],selection_sha256=decision["development_choice_sha256"],
                evidence="synthetic_simulation",training_permitted=False,hardware_measurements=None,
                episodes=episodes,choices=choices,unique_executions=decision["unique_executions"])


def validate(dataset):
    """Compare all values and JSON types to an independent export of the pinned sources."""
    reference = export()
    if dataset.get("selector_sha256") != SHA:
        raise ValueError("Selector source hash mismatch")
    if encoded(dataset) != encoded(reference):
        raise ValueError("Dataset differs from the pinned episode, decision or split evidence")
    return dict(episodes=len(dataset["episodes"]), choices=len(dataset["choices"]),
                marks=sum(len(row["outputs"]["marks"]) for row in dataset["episodes"]),
                unique_executions=sum(dataset["unique_executions"].values()))


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--validate",type=Path,metavar="DATASET")
    args = parser.parse_args()
    print(encoded(validate(json.loads(args.validate.read_bytes())) if args.validate else export()),end="")
