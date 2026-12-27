"""Versioned paired design inputs and observed task labels for one tolerance cohort."""
import json
from pathlib import Path
from . import embodiment_ak70_tolerance_decision as decision

fmt=decision.fmt
SOURCE=("embodiment-ak70-tolerance-decision-v1.json",
        "238c69482776fb7f252c1de2afc1ecb2c4a8f3f3fba68f73743a2caeec1f9d31")
ROLE="retrospective_design_evaluation"


def outcome(row):
    observed=row.get("trace_sha256") is not None
    if observed != (row["metrics"] is not None) or observed != (row["status"] in ("passed","failed")):
        raise ValueError("Inconsistent observed task label")
    return dict(status=row["status"],dynamic_pass=(row["status"]=="passed") if observed else None,
                metrics=row["metrics"],failures=row["failures"],trace_sha256=row["trace_sha256"])


def verify_partition(dataset):
    ids=[e["id"] for e in dataset["episodes"]]
    keys=[(e["input"]["offset_mm"],e["input"]["task"]) for e in dataset["episodes"]]
    required={(i,t) for i in decision.OFFSETS_MM for t in decision.TASKS}
    if len(ids)!=len(set(ids)) or len(keys)!=len(required) or set(keys)!=required:
        raise ValueError("Missing or repeated design/task episode")
    group=dataset["split_group"]
    if any(e["group_id"]!=group["id"] or e["role"]!=ROLE for e in dataset["episodes"]):
        raise ValueError("Sibling episode split leakage")


def export(root=fmt.ROOT):
    record=fmt.read(root,*SOURCE)
    obs,identities,plan=decision.read_evidence(root)
    if (fmt.encode(obs)!=fmt.encode(record["observations"]) or fmt.encode(identities)!=fmt.encode(record["design_ids"])
            or record["sources"]!=dict((decision.NOMINAL,decision.SAMPLES))
            or plan["policy_sha256"]!=record["policy_sha256"]):
        raise ValueError("Different published episode lineage")
    nominal,sampled=(fmt.read(root,*r) for r in (decision.NOMINAL,decision.SAMPLES))
    cohort=fmt.digest(["ak70_length_tolerance",sampled["plan_sha256"],nominal["plan_sha256"]])
    episodes,commissioning={},{}
    for offset in decision.OFFSETS_MM:
        if offset==0:
            doc,source,prefix=nominal,decision.NOMINAL,""
            props,mass=sampled["nominal_properties"],sampled["nominal_mass_kg"]
        else:
            (idx,doc),=[(idx,s) for idx,s in enumerate(sampled["samples"]) if s["offset_m"]*1000==offset]
            source,prefix=decision.SAMPLES,f"/samples/{idx}"
            props,mass=doc["properties"],doc["mass_kg"]
        release_id=fmt.digest(doc["release"]) if doc["release"] is not None else None
        commission_id=fmt.digest([cohort,identities[offset],"commissioning"])
        phases={}
        for phase in ("movement","hold"):
            row=obs[offset].get(phase)
            if row:
                phases[phase]=dict(**row,pointer=f"{prefix}/commissioning/{phase}/run/trace")
        commissioning[commission_id]=dict(source=source[0],release_sha256=release_id,
            release_pointer=f"{prefix}/release" if release_id else None, phases=phases)
        for task in decision.TASKS:
            r=doc["tasks"][task]
            body=dict(offset_mm=offset,length_m=props["beam"]["length_m"],mass_kg=mass,
                      design_sha256=identities[offset],nominal_design_sha256=identities[0],drive=plan["design"]["drive"],
                      section=props["beam"]["section"],material_id=props["beam"]["material_id"],
                      task=task,goal_m=plan["goals_m"][task],payload_kg=plan["payload_kg"],ticks=64,rates_hz=plan["rates_hz"],
                      policy_sha256=plan["policy_sha256"],ik_seed_rule=plan["task_seeds"][task],
                      commissioning_id=commission_id,release_sha256=release_id)
            eid=fmt.digest([cohort,identities[offset],task])
            observed=outcome(obs[offset][task])
            episodes[eid]=dict(id=eid,group_id=cohort,role=ROLE,input=body,
                output=dict(**observed,command_m=r.get("command_m"),seed_rad=r.get("seed_rad"),simulation_checks=r.get("checks")),
                source=source[0],episode_pointer=f"{prefix}/tasks/{task}",
                trace_pointer=f"{prefix}/tasks/{task}/run/trace" if observed["trace_sha256"] else None)
    decisions={}
    for name,published in record["decisions"].items():
        receipt=decision.decide(obs,identities[0],published["caps"])
        if fmt.encode(receipt)!=fmt.encode(published):
            raise ValueError("Decision mismatch")
        decisions[name]=dict(source_pointer=f"/decisions/{name}",source=SOURCE[0],receipt=receipt)
    result=dict(schema="daedalus.embodiment.ak70_tolerance_episodes.v1",
                sources=dict((SOURCE,decision.NOMINAL,decision.SAMPLES)),provenance="synthetic_closed_loop_simulation",
                policy="frozen radial Cartesian policy",split_group=dict(id=cohort,role=ROLE,
                    rule="Keep both tasks and all three related lengths together. No independent fold within cohort."),
                commissioning=commissioning,episodes=list(episodes.values()),decisions=decisions,
                usage="Paired design evaluation only. Four budget decisions reuse six task episodes and three "
                      "commissioning events. Discrete samples; no policy-training, continuous-tolerance or hardware labels.")
    verify_partition(result)
    return result


def read_dataset(path,root=fmt.ROOT):
    data=json.loads(Path(path).read_bytes())
    verify_partition(data)
    if fmt.encode(data)!=fmt.encode(export(root)):
        raise ValueError("Changed dataset content or provenance")
    return data


if __name__=="__main__":
    print(json.dumps(export(),sort_keys=True,indent=2,allow_nan=False))
