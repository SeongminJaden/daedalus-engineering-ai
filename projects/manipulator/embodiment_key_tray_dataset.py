"""Package two synthetic key-tray episodes and score their authenticated horizons offline."""
import argparse
from pathlib import Path

from . import embodiment_reed_horizon_choice as horizon

dataset=horizon.dataset
digest=dataset.prior.digest
PINS={
    "4.0":("embodiment-key-tray-nominal-v1.json","818ad5214412a8b56362ac9484baac6997d5d3e107a5e62dc1585b4b291651fa"),
    "4.1":("embodiment-key-tray-transfer-v1.json","842ea6ceb5d7f9f3ec238e559e3d2df6c825751c545a37cc98bad58c24a8490b")}
CHOICE="embodiment-two-fixture-horizons-v1.json"
CHOICE_SHA="1f118277b828da9325ffb3d6087a60da93c1e700ee9810f8730bd3f22c48dbae"
EXPORT_SHA="c01eacc620fd3190afa686964e356ae3b202821348d64d3bdd5cd9be42be9159"


def outcomes(data):
    results={}
    for label,count in (("primary_first_mark",1),("exploratory_full_route",2)):
        caps=data["caps"][label]
        scores={w:horizon.score(case,count,caps) for w,case in data["cases"].items()}
        eligible=sorted(w for w,s in scores.items() if s["status"]=="feasible")
        results[label]=dict(required_marks=count,scores=scores,observed_eligible=eligible,
                            historical_choice=data["prior_choices"][label])
    return results


def export():
    records={w:dataset.pinned(dataset.ROOT/name,sha) for w,(name,sha) in PINS.items()}
    decision=dataset.pinned(dataset.ROOT/CHOICE,CHOICE_SHA)
    ref=records["4.1"]["receipt"]["body"]
    nominal=records["4.0"]["receipt"]["body"]
    shared=("task","goals_mm","policy_sha256","model_source_sha256","limits","selection_caps","mass_limit_kg",
            "prefix_selection","exclusions_sha256")
    if (any(nominal[k]!=ref[k] for k in shared) or nominal["comparison_source_sha256"]!=PINS["4.1"][1]
        or ref["prefix_selection"]["source_sha256"]!=CHOICE_SHA or decision["model_sha256"]!=ref["policy_sha256"]):
        raise ValueError("Unmatched paired source lineage")
    cases={}
    unique=set()
    group_id=digest([ref["task"],ref["goals_mm"],ref["policy_sha256"],ref["exclusions_sha256"]])
    for wall,r in records.items():
        b=r["receipt"]["body"]
        if (digest(b)!=r["receipt"]["sha256"] or digest(r["release"])!=b["release_sha256"]
            or any(b[k]!=decision["design_lineage"][wall][k] for k in ("design_sha256","release_sha256"))):
            raise ValueError("Changed design or commissioning release")
        state=r["release"]
        marks=[]
        for index,(leg,xyz) in enumerate(zip(r["legs"],ref["goals_mm"],strict=True)):
            if leg["start"]!=state or leg["goal_m"]!=[v/1000 for v in xyz]:
                raise ValueError("Task or achieved-state mismatch")
            phase=r["phases"][f"mark_{index+1}"]
            run=leg["run"]
            if phase["status"]!=leg["status"]:
                raise ValueError("Conflicting phase status")
            if run is None:
                if phase["metrics"] is not None or phase.get("trace_sha256") is not None:
                    raise ValueError("Unobserved mark has measurements")
                state=None
            else:
                trace=run["trace_sha256"]
                if trace!=digest(run["trace"]) or trace!=phase["trace_sha256"] or trace in unique:
                    raise ValueError("Trace digest mismatch or duplicate execution")
                unique.add(trace)
                final=run["trace"][-1]
                state={k:final[k] for k in ("q_rad","qd_rad_s","reference_q_rad")}
                if leg["status"]!="passed" or run["stress_pa"]>b["selection_caps"]["stress_pa"] or run["peak_requested_nm"]>b["selection_caps"]["requested_nm"]:
                    state=None
            marks.append(dict(index=index,source_pointer=f"/legs/{index}",policy=leg["policy"],gates=leg["gates"],
                              source_status=leg["status"],request=leg.get("request"),start_sha256=digest(leg["start"]) if leg["start"] else None,
                              continued_state_sha256=digest(state) if state else None,reason=leg.get("reason"),
                              blocked_by_first_mark_failures=(r["first_mark_result"]["failures"]
                                  if index==1 and leg["status"]=="blocked" else None)))
        cases[wall]=dict(episode_id=digest([group_id,b["design_sha256"],b["release_sha256"]]),group_id=group_id,
                         role="prospectively_selected_design" if wall=="4.1" else "retrospective_comparator",
                         source_file=PINS[wall][0],design_sha256=b["design_sha256"],release_sha256=b["release_sha256"],
                         mass_kg=r["mass_kg"],phases=r["phases"],marks=marks)
    data=dict(schema="daedalus.embodiment.key_tray_dataset.v1",sources={n:h for n,h in PINS.values()},
              decision_source={CHOICE:CHOICE_SHA},group_id=group_id,usage="Synthetic evaluation only; no training or reselection.",
              task=ref["task"],goals_mm=ref["goals_mm"],exclusions_sha256=ref["exclusions_sha256"],
              model_sha256=ref["policy_sha256"],model_source_sha256=ref["model_source_sha256"],limits=ref["limits"],
              commissioning_ticks=[64,16],controller_plant_hz=[32,256],cases=cases,
              prior_choices={"primary_first_mark":decision["scenarios"]["prefix"]["registered"]["choice"],
                             "exploratory_full_route":decision["scenarios"]["full"]["registered"]["choice"]},
              caps={"primary_first_mark":ref["prefix_selection"]["caps"],
                    "exploratory_full_route":dict(ref["selection_caps"],mass_kg=ref["mass_limit_kg"])})
    data["recorded_decision"]=outcomes(data)
    for wall,r in records.items():
        first=data["recorded_decision"]["primary_first_mark"]["scores"][wall]
        full=data["recorded_decision"]["exploratory_full_route"]["scores"][wall]
        if (first!=r["first_mark_result"] or full["failures"]!=r["score"]["failures"]
            or full["complete_elapsed_s"]!=r["score"]["elapsed_s"]["200"]):
            raise ValueError("Horizon score differs from source")
    return data


def consume(path):
    data=dataset.pinned(path,EXPORT_SHA)
    reconstructed=outcomes(data)
    if reconstructed!=data["recorded_decision"]:
        raise ValueError("Decision reconstruction failed")
    return reconstructed


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--consume",type=Path)
    args=parser.parse_args()
    print(dataset.prior.encoded(consume(args.consume) if args.consume else export()),end="")
