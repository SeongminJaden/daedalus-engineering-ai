"""Exact empirical Pareto set and one-cap breakpoints over authenticated selection marks."""
import hashlib
import json
import math

from . import embodiment_payload_decision_receipt as receipt

ARCHIVE=receipt.ARCHIVE.with_name("embodiment-payload-cap-frontier-v1.json")
RECEIPT_SHA="71c53f2723a1fd4a88e4eabd2327c2c5c83b31062ebc5e39efe59f91a463df19"
OBJECTIVES=("mass_kg","requested_nm","stress_pa","tracking_m")


def frontier(scores):
    eligible=sorted(w for w,r in scores.items() if r["status"]=="passed")
    def dominates(a,b):
        x,y=scores[a]["peaks"],scores[b]["peaks"]
        return all(x[k]<=y[k] for k in OBJECTIVES) and any(x[k]<y[k] for k in OBJECTIVES)
    return [w for w in eligible if not any(dominates(other,w) for other in eligible)]


def intervals(scores,caps,metric):
    # Original mark-gate failures and missing measurements never enter a cap sweep.
    usable={w:r for w,r in scores.items() if not r["failures"] and not r["missing"]
            and r["observed_marks"]==r["required_marks"] and all(k in r["peaks"] for k in OBJECTIVES)
            and all(r["peaks"][k]<=caps[k] for k in OBJECTIVES if k!=metric)}
    cuts=sorted({0.,*(r["peaks"][metric] for r in usable.values())})
    rows=[]
    for i,low in enumerate(cuts):
        passing=sorted(w for w,r in usable.items() if r["peaks"][metric]<=low)
        rows.append(dict(lower_inclusive=low,upper_exclusive=cuts[i+1] if i+1<len(cuts) else None,
                         entering=sorted(w for w,r in usable.items() if r["peaks"][metric]==low),
                         feasible=passing,minimum_mass_choice=min(passing,key=lambda w:(usable[w]["peaks"]["mass_kg"],w),default=None)))
    return rows


def audit():
    if hashlib.sha256(receipt.ARCHIVE.read_bytes()).hexdigest()!=RECEIPT_SHA:
        raise ValueError("Receipt hash mismatch")
    if hashlib.sha256(receipt.dataset.ARCHIVE.read_bytes()).hexdigest()!=receipt.DATA_SHA:
        raise ValueError("Dataset hash mismatch")
    view=receipt.dataset.read(receipt.dataset.ARCHIVE,"design_selection")
    registered=json.loads(receipt.ARCHIVE.read_bytes())["receipt"]["entries"]["registered"]
    caps=registered["caps"]
    scores=receipt.scores(view,caps)
    if scores!=registered["gauges"]:
        raise ValueError("Archive and mark recomputation differ")
    sweeps={}
    for metric in ("stress_pa","requested_nm"):
        rows=intervals(scores,caps,metric)
        checks=[]
        for row in rows:
            cut=row["lower_inclusive"]
            for probe in (math.nextafter(cut,-math.inf),cut,math.nextafter(cut,math.inf)):
                if probe<0:
                    continue
                direct=receipt.scores(view,dict(caps,**{metric:probe}))
                passed=sorted(w for w,r in direct.items() if r["status"]=="passed")
                predicted=next(r["feasible"] for r in rows if r["lower_inclusive"]<=probe and
                               (r["upper_exclusive"] is None or probe<r["upper_exclusive"]))
                if passed!=predicted:
                    raise ValueError("Breakpoint inconsistent with direct screen")
                checks.append(dict(cap=probe,feasible=passed))
        sweeps[metric]=dict(intervals=rows,direct_checks=checks)
    witnesses={}
    for w,r in scores.items():
        witnesses[w]={}
        for metric,identifier in r["witness_ids"].items():
            if metric=="mass_kg":
                witnesses[w][metric]=dict(design_sha256=identifier)
                continue
            mark=view["marks"][identifier]
            group=view["groups"][mark["group_id"]]
            witnesses[w][metric]=dict(mark_id=identifier,payload_g=group["payload_g"],site=mark["site"],
                                       trace_sha256=mark["trace_sha256"])
    return dict(schema="daedalus.payload_cap_frontier.v1",split="design_selection",source_sha256=receipt.DATA_SHA,
                receipt_sha256=RECEIPT_SHA,objectives=OBJECTIVES,registered_caps=caps,scores=scores,
                witnesses=witnesses,pareto=frontier(scores),sweeps=sweeps)


if __name__=="__main__":
    print(receipt.dataset.encoded(audit()),end="")
