"""Versioned design-decision inputs and censored episode labels for two ordered fixtures."""
import argparse
import json
from pathlib import Path

from . import embodiment_equivariant_wall_dataset as io

DEV = ("embodiment-drive-family-folds-v1.json","2bb56b7da8f51bec26f40c6fe4abfa5b6f00d75ce1520e85ead82bb28e30bafd")

SOURCE = ("embodiment-paired-drive-holdout-v1.json",
          "23c5ae2b51d9aff3c13bab89174f0acaf3c25bbaeba03629f8fe78c8c362c8b7")
digest = io.prior.digest


def pinned(ref):
    return io.pinned(io.ROOT/ref[0],ref[1])


def decision_inputs():
    """Build the decision table using only the four-family source."""
    dev = pinned(DEV)
    choices = {}
    for name,scenario in dev["scenarios"].items():
        folds = scenario["folds"]
        chosen = {row["choice"] for row in folds.values()}
        if set(folds)!=set(dev["task_sha256"]) or len(chosen)!=1:
            raise ValueError("Missing or inconsistent development fold decisions")
        choices[name] = dict(candidate=chosen.pop(),budgets=scenario["budgets"])
    body = dict(sources=dict([DEV]),groups=dev["task_sha256"],identities=dev["candidates"],choices=choices)
    seal = {"sha256":digest(body)}
    rows = []
    for name,rule in sorted(body["choices"].items()):
        rows.append(dict(id=digest([seal["sha256"],name]),context=name,budgets=rule["budgets"],
                         chosen_candidate=rule["candidate"],status="selected" if rule["candidate"] else "abstained"))
    return dict(split="design_selection",source=dict([DEV]),seal_sha256=seal["sha256"],
                families=body["groups"],candidates=body["identities"],decisions=rows)


def export():
    selection = decision_inputs()
    src = pinned(SOURCE)
    if src["seal"]["sha256"]!=selection["seal_sha256"] or set(selection["families"].values()) & set(src["evaluation_groups"].values()):
        raise ValueError("Invalid selection seal or overlapping evaluation groups")
    families,episodes,marks = {},[],{}
    seen = set()
    for family,group in sorted(src["evaluation_groups"].items()):
        archive = pinned(src["sources"][family])
        task = archive["task"]
        if digest(task["goals_m"])!=group or group!=task["task_sha256"]:
            raise ValueError("Different held-out task or source")
        families[family]=dict(group_id=group,protocol=archive["protocol"],source=src["sources"][family],
                               ordered_goals_m=task["goals_m"])
        for candidate,identity in sorted(selection["candidates"].items()):
            episode_id=digest([group,candidate,identity])
            observed=src["episodes"][family].get(candidate)
            row=dict(id=episode_id,group_id=group,candidate=candidate,family=family,required_marks=len(task["goals_m"]),
                     status="unassessed",reason="policy mode not executed",mark_ids=None)
            if observed is not None:
                raw=task["cases"][identity["drive"]]
                if raw["identity"]!=identity or observed["start_sha256"]!=identity["start_sha256"]:
                    raise ValueError("Design, policy or commissioning mismatch")
                row.update(status="observed",reason=None,mark_ids=[])
                for index,(mark,leg) in enumerate(zip(observed["marks"],raw["modes"][observed["mode"]]["legs"],strict=True)):
                    mark_id=digest([episode_id,index])
                    key=mark["execution_key"]
                    run=leg["outcome"]["run"] if leg["outcome"] else None
                    if (mark["status"]!=leg["status"] or
                            (digest(run["trace"]) if run else None)!=mark["trace_sha256"] or
                            (key is not None and key in seen)):
                        raise ValueError("Inconsistent or duplicate execution")
                    if key is not None:
                        seen.add(key)
                    marks[mark_id]=dict(episode_id=episode_id,ordinal=index+1,goal_m=leg["goal_m"],
                                        start_sha256=digest(leg["start"]) if leg["start"] else None,
                                        source_pointer=f"/task/cases/{identity['drive']}/modes/{observed['mode']}/legs/{index}",
                                        **mark)
                    row["mark_ids"].append(mark_id)
            episodes.append(row)
    if len(seen)!=src["observed_executions"]:
        raise ValueError("Incomplete execution coverage")
    scores={}
    for decision in selection["decisions"]:
        result=src["scenarios"][decision["context"]]
        if result["frozen_choice"]!=decision["chosen_candidate"]:
            raise ValueError("Changed decision after seeing evaluation outcomes")
        scores[decision["id"]]=dict(status=result["status"],candidate_scores=result["candidates"],
                                     observed_oracle=result["observed_oracle"],observed_mass_regret_kg=result["observed_mass_regret_kg"])
    return dict(schema="daedalus.paired_drive_evaluation_dataset.v1",source=dict([SOURCE]),synthetic=True,
                training_permitted=False,selection=selection,
                evaluation=dict(split="held_out_from_selection",families=families,episodes=episodes,marks=marks,
                                decision_scores=scores,unique_executions=len(seen),limits=src["limits"],
                                scope="Retrospective evaluation. Releases shared across fixtures per drive."))


def read(path, view):
    if view not in ("selection","evaluation","all"):
        raise ValueError("Unknown dataset view")
    doc=json.loads(Path(path).read_bytes())
    if digest(doc)!=digest(export()):
        raise ValueError("Dataset differs from authenticated decision and outcome sources")
    return doc if view=="all" else doc[view]


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--view",choices=("all","selection","evaluation"),default="all")
    parser.add_argument("--input",type=Path)
    args=parser.parse_args()
    if args.input:
        result=read(args.input,args.view)
    elif args.view=="selection":
        result=decision_inputs()
    else:
        doc=export()
        result=doc if args.view=="all" else doc[args.view]
    print(io.prior.encoded(result),end="")
