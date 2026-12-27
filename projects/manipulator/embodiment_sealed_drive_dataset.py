"""Versioned split-scoped input and outcome bundles for two commissioned shoulder drives."""
import json
from pathlib import Path
from . import embodiment_encoder_sealed_drive_transfer as study

fmt=study.fmt
DECISION=("embodiment-encoder-sealed-drive-transfer-v1.json",
          "e51d4ee7116f201b3a4a450b0b4eb3e061eb8d2ffc41073420a68348af1fa1fe")


def development_bundle(root):
    inputs=study.development(root)
    return dict(role="design_selection",task="encoder",source_hashes=dict(study.panel.PINS[k] for k in study.DRIVES),
                inputs=inputs,group_id=fmt.digest(["encoder",inputs["protocol"]["goal_m"],inputs["protocol"]["policy_sha256"]]))


def reconstruct(bundle,root=fmt.ROOT):
    # Only the two development source files may be accessed by this reader.
    if fmt.encode(bundle)!=fmt.encode(development_bundle(root)):
        raise ValueError("Selection requires the authenticated encoder bundle")
    return [study.seal(bundle["inputs"],cap) for cap in study.CAPS]


def export(root=fmt.ROOT):
    dev=development_bundle(root)
    choices=[study.seal(dev["inputs"],cap) for cap in study.CAPS]
    record=fmt.read(root,*DECISION)
    if fmt.encode(dev["inputs"])!=fmt.encode(record["development"]) or choices!=record["decisions"]:
        raise ValueError("Published choice mismatch")
    panel=study.panel.export(root)
    archived=fmt.read(root,*study.PANEL)
    if fmt.digest(panel)!=archived["dataset_sha256"] or fmt.encode(panel)!=fmt.encode(archived["dataset"]):
        raise ValueError("Published panel mismatch")
    transfer_rows={r["drive"]:r for r in panel["rows"] if r["task"]=="drain"}
    results=[study.score(c,transfer_rows) for c in choices]
    if results!=record["scores"]:
        raise ValueError("Different transfer scores")
    group_id=fmt.digest(["drain",panel["goals_m"]["drain"],panel["policy_sha256"]])
    transfer=dict(role="previously_studied_transfer",task="drain",group_id=group_id,goal_m=panel["goals_m"]["drain"],
                  policy_sha256=panel["policy_sha256"],rows=transfer_rows)
    # Link budgets to outcomes without treating the same motion as another execution.
    episodes=[]
    for row in panel["rows"]:
        drive=row["drive"]
        identity=panel["drives"][drive]
        group=group_id if row["task"]=="drain" else dev["group_id"]
        episode_id=fmt.digest([group,identity["design"],identity["release_sha256"]])
        episodes.append(dict(id=episode_id,fixture_group=group,drive=drive,task=row["task"],
                             design=identity["design"],release_sha256=identity["release_sha256"],
                             commissioning_trace_sha256=identity["commissioning_traces"],trace_sha256=row["trace_sha256"],
                             source=row["source"],trace_pointer="/run/trace" if row["trace_sha256"] else None,
                             observed=row["dynamic_pass"] is not None,passed=row["dynamic_pass"],metrics=row["metrics"]))
    return dict(schema="daedalus.embodiment.sealed_drive_dataset.v1",sources={**dict((DECISION,study.PANEL)),**panel["sources"]},
                development=dev,transfer=transfer,episodes=episodes,decisions=choices,transfer_scores=results,
                usage="Synthetic retrospective design evaluation. Group by fixture and track shared commissioning traces. "
                      "One missing comparator, no fresh holdout or hardware evidence.")


def read_dataset(path,root=fmt.ROOT):
    data=json.loads(Path(path).read_bytes())
    if fmt.encode(data)!=fmt.encode(export(root)):
        raise ValueError("Changed dataset content or source lineage")
    return data


if __name__=="__main__":
    print(json.dumps(export(),sort_keys=True,indent=2,allow_nan=False))
