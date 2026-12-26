"""Joint wall and timing choice using four pinned key-tray episodes and complete horizon evidence."""
from . import embodiment_key_tray_dataset as data
from . import embodiment_reed_horizon_choice as horizon

BASE_SHA = data.EXPORT_SHA
SLOW = {
    "4.0":("embodiment-key-tray-nominal-20tick-v1.json","e8c67cb3cfc6c527db9f98e718fdba80c57209bf6a01913950730fc8e90d3134"),
    "4.1":("embodiment-key-tray-20tick-v1.json","ed669e7d9e57b0876a7dea7b7e5c1e0828228ea6229dbbe5626bcbc46d10a40f")}
OBJECTIVES=("observed_s","mass_kg","requested_nm","stress_pa")


def bind(baseline,slow):
    records={}
    for wall,case in baseline["cases"].items():
        trial=slow[wall]
        receipt=trial["receipt"]
        b=receipt["body"]
        if (data.digest(b)!=receipt["sha256"] or b["control_sha256"]!=baseline["sources"][case["source_file"]]
            or b["policy_sha256"]!=baseline["model_sha256"] or b["model_source_sha256"]!=baseline["model_source_sha256"]
            or b["release_sha256"]!=case["release_sha256"] or data.digest(trial["release"])!=case["release_sha256"]
            or b["design_sha256"]!=case["design_sha256"] or b["goals_mm"]!=baseline["goals_mm"]
            or b["task"]["payload_kg"]!=baseline["task"]["payload_kg"] or b["exclusions_sha256"]!=baseline["exclusions_sha256"]
            or b["limits"]!=baseline["limits"] or trial["mass_kg"]!=case["mass_kg"] or b["new_ticks"]!=[20,20]
            or b["old_ticks"]!=[16,16] or trial["rates_hz"]!=baseline["controller_plant_hz"]):
            raise ValueError("Incompatible design, task, policy, release or clock")
        for name in ("movement","hold"):
            if case["phases"][name]!=trial["phases"][name]:
                raise ValueError("Different commissioning evidence")
        if trial["original_trace_sha256"]!=[case["phases"][f"mark_{i}"].get("trace_sha256") for i in (1,2)]:
            raise ValueError("Wrong baseline traces")
        for ticks,phases in [(16,case["phases"]),(20,trial["phases"])]:
            records[f"{wall}/{ticks}"]=dict(mass_kg=case["mass_kg"],phases=phases,wall_mm=wall,
                ticks_per_leg=ticks,source_sha256=baseline["sources"][case["source_file"]] if ticks==16 else SLOW[wall][1],
                design_sha256=case["design_sha256"],release_sha256=case["release_sha256"])
    return records


def decide(records,count,caps):
    scores={key:horizon.score(record,count,caps) for key,record in records.items()}
    feasible=[key for key,s in scores.items() if s["status"]=="feasible"]
    def costs(key):
        return tuple(scores[key]["measured"][k] for k in OBJECTIVES)
    frontier=[key for key in feasible if not any(
        costs(other)!=costs(key) and all(a<=b for a,b in zip(costs(other),costs(key))) for other in feasible)]
    return dict(caps=caps,required_marks=count,scores=scores,frontier=sorted(frontier),
                fastest=min(feasible,key=lambda k:(*costs(k),k),default=None),
                lightest=min(feasible,key=lambda k:(costs(k)[1],*costs(k),k),default=None))


def audit():
    baseline=data.dataset.pinned(data.dataset.ROOT/"embodiment-key-tray-dataset-v1.json",BASE_SHA)
    slow={w:data.dataset.pinned(data.dataset.ROOT/n,h) for w,(n,h) in SLOW.items()}
    records=bind(baseline,slow)
    scenarios={}
    for h,n in [("primary_first_mark",1),("exploratory_full_route",2)]:
        original=baseline["caps"][h]
        relaxed=dict(original,deadline_s=(80+20*n)/32)
        scenarios[h]={label:decide(records,n,caps) for label,caps in [
            ("original_deadline",original),("revised_deadline",relaxed),
            ("torque_reserve",dict(relaxed,requested_nm=3.95)),("stress_reserve",dict(relaxed,stress_pa=93000.)),
            ("both_reserves",dict(relaxed,requested_nm=3.95,stress_pa=93000.))]}
    return dict(schema="daedalus.key_tray_schedule_frontier.v1",split="reused fixture; retrospective timing and budget analysis",
                paired_16_dataset_sha256=BASE_SHA,slow_sources=SLOW,policy_sha256=baseline["model_sha256"],
                goals_mm=baseline["goals_mm"],objectives=list(OBJECTIVES),scenarios=scenarios,
                sources={k:{f:r[f] for f in ("wall_mm","ticks_per_leg","source_sha256","design_sha256","release_sha256")}
                         for k,r in records.items()})


if __name__=="__main__":
    print(data.dataset.prior.encoded(audit()),end="")
