"""Compare the observed first inspection mark and requested full-route decisions separately."""
from . import embodiment_equivariant_wall_dataset as dataset

PINS={"4.0":("embodiment-reed-switch-nominal-v1.json","582f683c6d18dafe71e0cba00ba5b58fa196e0c61ac40db878c14178dcd07adc"),
      "4.1":("embodiment-reed-switch-transfer-v1.json","86498474240cb5eb5a18cfce7e7c92dd0556817f6cb80e3fff7163426ccc9533")}
SHARED=("task","goals_mm","policy_sha256","model_source_sha256","exclusions_sha256","limits","selection_caps","mass_limit_kg")


def bind(records):
    left,right=(records[w]["receipt"]["body"] for w in ("4.0","4.1"))
    if (any(left[k]!=right[k] for k in SHARED) or left["design_sha256"]==right["design_sha256"]
        or left["release_sha256"]==right["release_sha256"] or left["control_sha256"]!=PINS["4.1"][1]):
        raise ValueError("Unmatched task, model, design or release")
    for record in records.values():
        b=record["receipt"]["body"]
        state=record["release"]
        if dataset.prior.digest(b)!=record["receipt"]["sha256"] or dataset.prior.digest(state)!=b["release_sha256"]:
            raise ValueError("Source seal mismatch")
        for i,(leg,xyz) in enumerate(zip(record["legs"],b["goals_mm"],strict=True)):
            row=record["phases"][f"mark_{i+1}"]
            if leg["start"]!=state or leg["goal_m"]!=[v/1000 for v in xyz] or row["status"]!=leg["status"]:
                raise ValueError("Inconsistent achieved-state handoff or goal")
            run=leg["run"]
            if run is None:
                if row["metrics"] is not None or (leg["status"]=="excluded" and (leg["policy"] is not None or not leg["reason"])):
                    raise ValueError("Unexecuted mark with unsupported outcome")
                state=None
            else:
                if dataset.prior.digest(run["trace"])!=row["trace_sha256"] or run["trace_sha256"]!=row["trace_sha256"]:
                    raise ValueError("Trace identity mismatch")
                state={k:run["trace"][-1][k] for k in ("q_rad","qd_rad_s","reference_q_rad")} if row["status"]=="passed" else None


def score(record,count,caps):
    names=["movement","hold"]+[f"mark_{n+1}" for n in range(count)]
    peaks={"stress_pa":None,"requested_nm":None}
    witnesses={}
    elapsed=0.
    failures=[]
    missing=[]
    for name in names:
        phase=record["phases"][name]
        m=phase["metrics"]
        if phase["status"]=="failed":
            failures.append(name)
        if not m:
            missing.append(name+"/"+phase["status"])
            continue
        elapsed+=m["observed_s"]
        for key in peaks:
            if peaks[key] is None or m[key]>peaks[key]:
                peaks[key]=m[key]
                witnesses[key]=name
    values=dict(mass_kg=record["mass_kg"],**peaks,observed_s=elapsed)
    failures.extend(k for k in ("mass_kg","stress_pa","requested_nm") if values[k] is not None and values[k]>caps[k])
    if elapsed>caps["deadline_s"]:
        failures.append("deadline_s")
    return dict(status="ineligible" if failures else "unknown" if missing else "feasible",
                measured=values,witnesses=witnesses,complete_elapsed_s=elapsed if not missing else None,
                failures=failures,missing=missing)


def decision(records,count,caps):
    if count not in (1,2):
        raise ValueError("Unregistered horizon")
    scores={w:score(r,count,caps) for w,r in records.items()}
    eligible=[w for w,r in scores.items() if r["status"]=="feasible"]
    objectives=("mass_kg","stress_pa","requested_nm")
    def costs(w):
        return tuple(scores[w]["measured"][k] for k in objectives)
    frontier=[w for w in eligible if not any(all(a<=b for a,b in zip(costs(other),costs(w))) and
                                             costs(other)!=costs(w) for other in eligible)]
    return dict(required_marks=count,caps=caps,scores=scores,feasible_frontier=sorted(frontier),
                mass_first_choice=min(eligible,key=lambda w:(*costs(w),w),default=None))


def audit():
    records={w:dataset.pinned(dataset.ROOT/name,sha) for w,(name,sha) in PINS.items()}
    bind(records)
    src=records["4.1"]["receipt"]["body"]
    base=dict(src["selection_caps"],mass_kg=src["mass_limit_kg"])
    scenarios={}
    for label,num in [("first_mark",1),("requested_route",2)]:
        caps=dict(base,deadline_s=(80+16*num)/32)
        scenarios[label]={k:decision(records,num,c) for k,c in [
            ("registered_stress",caps),("illustrative_91kpa",dict(caps,stress_pa=91000.))]}
    return dict(schema="daedalus.embodiment.reed_horizon_choice.v1",
                role="retrospective joint interpretation of previously evaluated fixture",sources=PINS,
                model_sha256=src["policy_sha256"],fixture=src["task"],goals_mm=src["goals_mm"],
                designs={w:{k:r["receipt"]["body"][k] for k in ("design_sha256","release_sha256")} for w,r in records.items()},
                exclusions={w:dict(status=r["legs"][1]["status"],reason=r["legs"][1].get("reason"),
                                   training_separation=r["legs"][1].get("training_separation")) for w,r in records.items()},
                scenarios=scenarios)


if __name__=="__main__":
    print(dataset.prior.encoded(audit()),end="")
