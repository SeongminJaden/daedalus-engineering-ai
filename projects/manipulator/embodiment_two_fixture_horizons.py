"""Require one fixed wall to cover the same declared horizon on manifold and reed-switch."""
from . import embodiment_reed_horizon_choice as reed

dataset=reed.dataset
HORIZON_SHA="21a57dea6ea8be9a753d3cfb04a4231fa78e0868be121c21014e00ef2f3b4444"
FAMILIES=("manifold","reed_switch")


def bind(packet,records):
    reed.bind(records)
    if dataset.prior.digest(packet)!=dataset.INPUT_SHA:
        raise ValueError("Manifold selection partition changed")
    result={k:{} for k in FAMILIES}
    ids=set()
    for wall,record in records.items():
        src=record["receipt"]["body"]
        design=packet["designs"][wall]
        if (src["policy_sha256"]!=packet["model_sha256"] or src["design_sha256"]!=design["design_sha256"]
            or src["release_sha256"]!=design["release_sha256"] or src["task"]["payload_kg"]!=packet["payload_kg"]
            or src["task"]["ticks"]!=packet["task"]["ordered_ticks"] or record["rates_hz"]!=packet["rates_hz"]
            or record["mass_kg"]!=design["mass_kg"] or record["commissioning_ticks"]!=packet["commissioning_ticks"]
            or src["goals_mm"]==packet["task"]["goals_mm"]):
            raise ValueError("Design, release, task or clock mismatch")
        for key,phase in design["commissioning"].items():
            if phase!=record["phases"][key]:
                raise ValueError("Shared commissioning phase differs")
        phases={**design["commissioning"],**{f"mark_{i+1}":m for i,m in enumerate(design["marks"])}}
        result["manifold"][wall]=dict(mass_kg=design["mass_kg"],phases=phases)
        result["reed_switch"][wall]=dict(mass_kg=record["mass_kg"],phases=record["phases"])
        for family in FAMILIES:
            for i in (1,2):
                trace=result[family][wall]["phases"][f"mark_{i}"].get("trace_sha256")
                if trace is not None:
                    if trace in ids:
                        raise ValueError("Repeated task evidence")
                    ids.add(trace)
    return result


def decide(episodes,marks,caps):
    if set(episodes)!=set(FAMILIES) or marks not in (1,2):
        raise ValueError("Both registered tasks and a registered horizon are required")
    candidates={}
    for wall in ("4.0","4.1"):
        by_task={}
        for family in FAMILIES:
            record=episodes[family].get(wall)
            by_task[family]=reed.score(record,marks,caps) if record else None
        failed=[k for k,s in by_task.items() if s and s["failures"]]
        missing=[k for k,s in by_task.items() if not s or s["missing"]]
        status="ineligible" if failed else "unknown" if missing else "feasible"
        candidates[wall]=dict(status=status,failed_tasks=failed,incomplete_tasks=missing,by_task=by_task)
    eligible=[w for w,c in candidates.items() if c["status"]=="feasible"]
    def rank(w):
        metrics=[s["measured"] for s in candidates[w]["by_task"].values()]
        return (metrics[0]["mass_kg"],max(m["stress_pa"] for m in metrics),max(m["requested_nm"] for m in metrics),w)
    return dict(required_marks_per_fixture=marks,caps=caps,candidates=candidates,eligible=eligible,
                choice=min(eligible,key=rank,default=None),objective=["min_mass_kg","min_worst_stress_pa","min_worst_requested_nm","wall_id"])


def audit():
    ds=dataset.pinned(dataset.ROOT/"embodiment-equivariant-wall-dataset-v1.json",dataset.EXPORT_SHA)
    previous=dataset.pinned(dataset.ROOT/"embodiment-reed-horizon-choice-v1.json",HORIZON_SHA)
    records={w:dataset.pinned(dataset.ROOT/name,sha) for w,(name,sha) in reed.PINS.items()}
    packet=ds["selection_inputs"]
    episodes=bind(packet,records)
    rt=records["4.1"]["receipt"]["body"]
    registered=dict(rt["selection_caps"],mass_kg=rt["mass_limit_kg"])
    scenarios={}
    for label,marks in [("prefix",1),("full",2)]:
        caps=dict(registered,deadline_s=sum(packet["commissioning_ticks"]+packet["task"]["ordered_ticks"][:marks])/packet["rates_hz"][0])
        base=decide(episodes,marks,caps)
        earlier=previous["scenarios"]["first_mark" if marks==1 else "requested_route"]["registered_stress"]
        if any(c["by_task"]["reed_switch"]!=earlier["scores"][w] for w,c in base["candidates"].items()):
            raise ValueError("Reed horizon score parity failed")
        scenarios[label]=dict(registered=base,illustrative_97kpa=decide(episodes,marks,dict(caps,stress_pa=97000.)))
    return dict(schema="daedalus.two_fixture_horizons.v1",sources=dict(manifold_dataset=dataset.EXPORT_SHA,
                reed_horizon=HORIZON_SHA,reed_runs=reed.PINS),model_sha256=packet["model_sha256"],
                role="retrospective combined decision; manifold selection and previously observed reed-switch transfer",
                goals_mm={"manifold":packet["task"]["goals_mm"],"reed_switch":rt["goals_mm"]},
                design_lineage={w:dict(design_sha256=d["design_sha256"],release_sha256=d["release_sha256"],
                    commissioning_trace_sha256=[d["commissioning"][k]["trace_sha256"] for k in ("movement","hold")])
                    for w,d in packet["designs"].items()},scenarios=scenarios)


if __name__=="__main__":
    print(dataset.prior.encoded(audit()),end="")
