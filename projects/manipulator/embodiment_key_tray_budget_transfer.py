"""Seal a stress-cap decision rule on two fixtures and score its transfer on paired key-tray data."""
import math

from . import embodiment_key_tray_dataset as target

io=target.dataset
DOMAIN_PA=(90000.,97000.)
DEV_SHA=target.CHOICE_SHA


def cuts(points):
    return sorted(set([*DOMAIN_PA,*[p for p in points if p is not None and DOMAIN_PA[0]<p<DOMAIN_PA[1]]]))


def at(rule,cap):
    if not math.isfinite(cap) or not DOMAIN_PA[0]<=cap<=DOMAIN_PA[1]:
        raise ValueError("Stress cap outside declared domain")
    eligible=[w for w,c in rule["candidates"].items() if c["complete"] and not c["other_failures"] and c["peak_pa"]<=cap]
    return min(eligible,key=lambda w:(rule["candidates"][w]["mass_kg"],rule["candidates"][w]["peak_pa"],w),default=None)


def freeze(dev):
    rules={}
    for horizon in ("prefix","full"):
        group=dev["scenarios"][horizon]["registered"]
        if set(group["candidates"])!={"4.0","4.1"}:
            raise ValueError("Missing development design")
        candidates={}
        for wall,case in group["candidates"].items():
            tasks=case["by_task"]
            if set(tasks)!={"manifold","reed_switch"} or any(r is None for r in tasks.values()):
                raise ValueError("Unexpected development task or missing task row")
            mass={r["measured"]["mass_kg"] for r in tasks.values()}
            if len(mass)!=1:
                raise ValueError("Inconsistent design mass")
            peak=max(r["measured"]["stress_pa"] for r in tasks.values())
            candidates[wall]=dict(mass_kg=mass.pop(),peak_pa=peak,
                witnesses=[k for k,r in tasks.items() if r["measured"]["stress_pa"]==peak],
                complete=all(not r["missing"] and r["complete_elapsed_s"] is not None for r in tasks.values()),
                other_failures=sorted({f for r in tasks.values() for f in r["failures"] if f!="stress_pa"}))
        rule=dict(candidates=candidates,fixed_caps={k:v for k,v in group["caps"].items() if k!="stress_pa"},
                  required_marks=group["required_marks_per_fixture"])
        rule["segments"]=segments(cuts(c["peak_pa"] for c in candidates.values() if c["complete"]),lambda p:at(rule,p))
        for key in ("registered","illustrative_97kpa"):
            original=dev["scenarios"][horizon][key]
            if at(rule,original["caps"]["stress_pa"])!=original["choice"]:
                raise ValueError("Archived mass-first choice mismatch")
        rules[horizon]=rule
    body=dict(development_sha256=DEV_SHA,model_sha256=dev["model_sha256"],design_lineage=dev["design_lineage"],
              domain_pa=DOMAIN_PA,rules=rules)
    return dict(body=body,sha256=io.prior.digest(body))


def segments(points,score):
    return [dict(lower_inclusive_pa=lo,upper_pa=hi,upper_inclusive=False,result=score(lo))
            for lo,hi in zip(points,points[1:])]+[dict(lower_inclusive_pa=points[-1],upper_pa=points[-1],
                                                     upper_inclusive=True,result=score(points[-1]))]


def evaluate(receipt,data):
    b=receipt["body"]
    if io.prior.digest(b)!=receipt["sha256"] or data["decision_source"]!={target.CHOICE:DEV_SHA} or data["model_sha256"]!=b["model_sha256"]:
        raise ValueError("Frozen rule or transfer lineage mismatch")
    for wall,case in data["cases"].items():
        if any(case[k]!=b["design_lineage"][wall][k] for k in ("design_sha256","release_sha256")):
            raise ValueError("Different design or commissioning release")
    evaluated={}
    for h,rule in b["rules"].items():
        cap_key="primary_first_mark" if h=="prefix" else "exploratory_full_route"
        if any(data["caps"][cap_key][k]!=v for k,v in rule["fixed_caps"].items()):
            raise ValueError("Changed fixed budget")
        def sample(cap):
            chosen=at(rule,cap)
            caps=dict(rule["fixed_caps"],stress_pa=cap)
            rows={w:target.horizon.score(c,rule["required_marks"],caps) for w,c in data["cases"].items()}
            feasible=[w for w,s in rows.items() if s["status"]=="feasible"]
            best=min(feasible,key=lambda w:rows[w]["measured"]["mass_kg"],default=None)
            regret=None
            if chosen in feasible and best and all(r["status"]!="unknown" for r in rows.values()):
                regret=rows[chosen]["measured"]["mass_kg"]-rows[best]["measured"]["mass_kg"]
            return dict(frozen_choice=chosen,chosen_status=rows[chosen]["status"] if chosen else "abstained",
                        candidate_status={w:r["status"] for w,r in rows.items()},best_observed=best,
                        missed_observed_feasible=bool(chosen is None and feasible),mass_regret_kg=regret)
        reference=data["recorded_decision"][cap_key]["scores"]
        points=cuts([*[s["lower_inclusive_pa"] for s in rule["segments"]],
                     *[r["measured"]["stress_pa"] for r in reference.values()]])
        evaluated[h]=segments(points,sample)
    return evaluated


def audit():
    dev=io.pinned(io.ROOT/target.CHOICE,DEV_SHA)
    rule=freeze(dev)
    data=io.pinned(io.ROOT/"embodiment-key-tray-dataset-v1.json",target.EXPORT_SHA)
    return dict(schema="daedalus.key_tray_budget_transfer.v1",rule=rule,target_sha256=target.EXPORT_SHA,
                role="Retrospective cap sensitivity; historical prospective endpoint was the 95 kPa first mark.",
                evaluated=evaluate(rule,data))


if __name__=="__main__":
    print(io.prior.encoded(audit()),end="")
