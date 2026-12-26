"""Recover joint mass/torque/stress requirements from two authenticated fixture evaluations."""
import math

from . import embodiment_paired_drive_evaluation_dataset as dataset

SOURCE=("embodiment-paired-drive-evaluation-dataset-v1.json",
        "d5bd163382746cec5632d642919f5c6989dea4d6d3cc25168493ad5e1d47e2cf")
AXES=("mass_kg","requested_torque_nm","stress_pa")
METRICS={"requested_torque_nm":"peak_requested_nm","stress_pa":"peak_stress_pa"}


def requirements(candidate, identity, evaluation):
    observations = []
    missing = []
    failed = []
    for family,task in sorted(evaluation["families"].items()):
        episodes = [ep for ep in evaluation["episodes"] if ep["candidate"]==candidate and ep["family"]==family]
        if len(episodes)!=1 or episodes[0]["group_id"]!=task["group_id"]:
            raise ValueError("Missing or duplicate candidate/fixture identity")
        ep=episodes[0]
        if ep["status"]=="unassessed" and ep["mark_ids"] is None:
            missing.append(family)
            continue
        if ep["status"]!="observed" or len(ep["mark_ids"])!=len(task["ordered_goals_m"]):
            raise ValueError("Incomplete episode")
        for ordinal,mark_id in enumerate(ep["mark_ids"],1):
            mark=evaluation["marks"][mark_id]
            if (mark["episode_id"]!=ep["id"] or mark["ordinal"]!=ordinal or
                    mark["goal_m"]!=task["ordered_goals_m"][ordinal-1]):
                raise ValueError("Changed mark order or goal")
            if mark["status"]!="passed":
                failed.append(mark_id)
                continue
            if not mark["physical_gates"] or not all(v is True for v in mark["physical_gates"].values()):
                raise ValueError("Contradictory physical outcome")
            if any(not math.isfinite(mark[m]) or mark[m]<0 for m in METRICS.values()):
                raise ValueError("Invalid measured peak")
            observations.append((family,mark_id,mark))
    values={"mass_kg":identity["mass_kg"]}
    witnesses={}
    for key,metric in METRICS.items():
        values[key]=None
        witnesses[key]=[]
        if observations and not (missing or failed):
            values[key]=max(mark[metric] for _,_,mark in observations)
            witnesses[key]=[dict(family=f,ordinal=m["ordinal"],mark_id=i,trace_sha256=m["trace_sha256"])
                            for f,i,m in observations if m[metric]==values[key]]
    return dict(required=values,witnesses=witnesses,missing=missing,failed=failed)


def inspect(rows,caps):
    if set(caps)!=set(AXES) or any(not math.isfinite(v) or v<=0 for v in caps.values()):
        raise ValueError("Positive finite mass, torque and stress caps required")
    scores={}
    for k,row in rows.items():
        margins={a:None if v is None else caps[a]-v for a,v in row["required"].items()}
        violations=[a for a,v in margins.items() if v is not None and v<0]
        status="ineligible" if violations or row["failed"] else "unassessed" if row["missing"] else "eligible"
        scores[k]=dict(status=status,margins=margins,violations=violations)
    eligible=sorted(k for k,s in scores.items() if s["status"]=="eligible")
    return dict(caps=caps,scores=scores,eligible=eligible,lightest_observed=min(eligible,key=lambda k:(rows[k]["required"]["mass_kg"],k),default=None))


def audit():
    doc=dataset.pinned(SOURCE)
    selection,ev=doc["selection"],doc["evaluation"]
    if selection["split"]!="design_selection" or ev["split"]!="held_out_from_selection" or doc["training_permitted"]:
        raise ValueError("Wrong dataset usage")
    rows={key:requirements(key,identity,ev) for key,identity in selection["candidates"].items()}
    contexts={}
    for d in selection["decisions"]:
        scored=inspect(rows,d["budgets"])
        source=ev["decision_scores"][d["id"]]
        # A missing episode has no source score even when its known mass alone exceeds a cap.
        if (scored["lightest_observed"]!=source["observed_oracle"] or
            any(scored["scores"][k]["status"]!=v["status"] for k,v in source["candidate_scores"].items() if not rows[k]["missing"])):
            raise ValueError("Archived observed result differs from reconstructed caps")
        contexts[d["context"]]=dict(frozen_choice=d["chosen_candidate"],diagnostic=scored)
    fixed=contexts["registered"]["diagnostic"]["caps"]
    boundaries={}
    for axis in AXES:
        points=sorted({r["required"][axis] for r in rows.values() if not (r["missing"] or r["failed"]) and
                       all(r["required"][a]<=fixed[a] for a in AXES if a!=axis)})
        segments=[]
        for point in points:
            below=inspect(rows,dict(fixed,**{axis:math.nextafter(point,0.)}))
            inclusive=inspect(rows,dict(fixed,**{axis:point}))
            segments.append(dict(at=point,eligible_below=below["eligible"],eligible_at=inclusive["eligible"],
                                 lightest_below=below["lightest_observed"],lightest_at=inclusive["lightest_observed"]))
        boundaries[axis]=segments
    return dict(schema="daedalus.drive_budget_boundaries.v1",source=dict([SOURCE]),decision_seal=selection["seal_sha256"],
                evaluation_groups={f:r["group_id"] for f,r in ev["families"].items()},requirements=rows,
                registered_contexts=contexts,one_axis_fixed_caps=fixed,inclusive_boundaries=boundaries,
                scope="Retrospective inverse budgets for two archived fixture episodes per observed mode. "
                      "Cap changes rescore measured peaks; controller dynamics and historical decisions stay fixed.")


if __name__=="__main__":
    print(dataset.io.prior.encoded(audit()),end="")
