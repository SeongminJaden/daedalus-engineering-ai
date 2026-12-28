"""Export grouped synthetic task episodes and paired design decisions from pinned archives."""
import json
from pathlib import Path

from . import embodiment_annular_arbor_choice as choice


io = choice.io
SOURCE = ("embodiment-annular-arbor-choice-v1.json",
          "e350425639d755698e6c0130905289602e135041d76add4ef1310b19762d5a1c")
ARC = "embodiment-annular-arc-replay-v1.json"
ROLE = "retrospective_evaluation_only"


def export(root=io.ROOT):
    decision = io.read(root, *SOURCE)
    if io.encode(decision) != io.encode(choice.report(root)):
        raise ValueError("Selection disagrees with verified task records")
    docs = {name: io.read(root, name, sha) for name, sha in decision["sources"].items()}
    evidence = decision["evidence"]
    group = io.digest([SOURCE[1], evidence["plans"], ROLE])
    traces, episodes, option_episodes = {}, {}, {}

    def store(phase, source, pointer, arm, task):
        run = phase["run"]
        trace_id = run["trace_sha256"]
        if trace_id != io.digest(run["trace"]):
            raise ValueError("Trace digest mismatch")
        value = dict(arm=arm, task=task, group_id=group, source=source, pointer=pointer,
                     samples=run["trace"], checks=phase["checks"])
        if trace_id in traces and traces[trace_id] != value:
            raise ValueError("Conflicting origin for trace")
        traces[trace_id] = value
        return trace_id

    for arm, label in choice.LABELS.items():
        design = docs[choice.DESIGN]["cases"][arm]["design"]
        station = docs[choice.STATION]["cases"][arm]
        arc = docs[ARC]["cases"][arm]
        arbor = docs[choice.ARBOR[0]]["cases"][label]
        commissioning = io.digest(arbor["start"])
        setup = [store(station[p], choice.STATION, f"/cases/{arm}/{p}/run", arm, "annular")
                 for p in ("approach", "hold")]
        for task, reference in (("arbor", "radial_endpoint"), ("annular", "endpoint"), ("annular", "segmented")):
            plan = evidence["plans"][task]
            episode_id = io.digest([group, design["arm_sha256"], plan["plan_sha256"], reference])
            if task == "arbor":
                row = evidence["arbor"][arm]
                ids = ([store(arbor, choice.ARBOR[0], f"/cases/{label}/run", arm, task)]
                       if arbor["run"] else [])
                expected = [row["trace_sha256"]] if row["trace_sha256"] else []
                arbor_id = episode_id
            else:
                key = f"{arm}/{reference}"
                row = evidence["annular"][key]
                if reference == "endpoint":
                    ids = [store(station["index"], choice.STATION, f"/cases/{arm}/index/run", arm, task)]
                else:
                    ids = [store(seg, ARC, f"/cases/{arm}/segments/{i}/run", arm, task)
                           for i, seg in enumerate(arc["segments"]) if seg["run"]]
                expected = row["trace_sha256"]
                option_episodes[key] = dict(arbor=arbor_id, annular=episode_id)
            if row["arm_sha256"] != design["arm_sha256"] or ids != expected:
                raise ValueError("Design or task trace mismatch")
            episodes[episode_id] = dict(group_id=group, arm=arm, arm_sha256=design["arm_sha256"],
                task=task, reference=reference, policy_sha256=plan["policy_sha256"],
                plan_sha256=plan["plan_sha256"], commissioning_release_sha256=commissioning,
                task_release_sha256=row["release_sha256"], setup_traces=setup if task=="annular" else [],
                task_traces=ids, status=row["observed"], source_status=row.get("source_status"),
                gate_failures=row.get("gate_failures"), metrics={k: row.get(k) for k in
                ("endpoint_m", "arc_m", "torque_nm", "stress_pa")})
    return dict(schema="daedalus.embodiment.annular-arbor.v1", sources={SOURCE[0]: SOURCE[1], **decision["sources"]},
                group=dict(id=group, role=ROLE, scope=decision["scope"]), tasks=evidence["plans"],
                protocol=evidence["common"], designs={arm: docs[choice.DESIGN]["cases"][arm]["design"] for arm in choice.LABELS},
                episodes=episodes, traces=traces, option_episodes=option_episodes, decisions=decision["decisions"])


def read_dataset(path, *, role=ROLE, root=io.ROOT):
    if role != ROLE:
        raise ValueError("All tasks and decisions share one retrospective evaluation group")
    doc = json.loads(Path(path).read_bytes())
    if io.encode(doc) != io.encode(export(root)):
        raise ValueError("Dataset differs from the pinned evaluation group")
    return doc


if __name__ == "__main__":
    print(json.dumps(export(), indent=2, sort_keys=True, allow_nan=False))
