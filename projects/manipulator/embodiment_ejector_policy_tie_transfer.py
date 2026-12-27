"""Policy-choice identifiability on an ejector fixture and transfer to a lattice family."""
import json
import math
from . import embodiment_grating_schedule_choice as archive

SOURCE = ("embodiment-stratified-design-choice-v1.json",
          "fb4e4e520933ce1e5e8098e1e4b4056de46130e2791ab9316a13909ddc878127")
TARGETS = ("lattice","height_45","height_95")
DESIGNS = ("3.59","3.61")
POLICIES = ("frozen","combined")
CAPS = dict(deadline_s=2.,mass_kg=1.2,requested_nm=3.7,stress_pa=92000.,tracking_m=.001)


def assess(cell):
    if not cell:
        return dict(status="missing",passed=None,trace=None)
    trace = cell.get("trace")
    measured = cell.get("measured")
    if not trace:
        if measured is not None or cell.get("passed") is not None:
            raise ValueError("Physical claim without a trace")
        return dict(status=cell["status"],passed=None,trace=None)
    if (type(cell.get("passed")) is not bool or not measured or
            any(k not in measured or not math.isfinite(measured[k]) for k in CAPS)):
        return dict(status="incomplete",passed=None,trace=trace)
    failed = [k for k,v in CAPS.items() if measured[k]>v]
    passed = cell["passed"] and not failed
    return dict(status="passed" if passed else "failed",passed=passed,failed_caps=failed,
                trace=trace,measured=measured)


def project(data, tasks):
    return [{"wall_mm":w,"policy":label,"identity":data["designs"][w]["identity"],
             "release":data["designs"][w]["release_sha256"],"model":data["models"][label],
             "cells":{t:data["designs"][w]["policies"][data["models"][label]].get(t) for t in tasks}}
            for w in DESIGNS for label in POLICIES]


def seal(development):
    if len(development)!=4 or any(set(d["cells"])!={"ejector"} for d in development):
        raise ValueError("Selection requires four ejector-only candidates")
    rows = []
    for d in development:
        verdict = assess(d["cells"]["ejector"])
        rows.append(dict(wall_mm=d["wall_mm"],policy=d["policy"],model=d["model"],release=d["release"],
                         arm_sha256=d["identity"]["arm_sha256"],mass_kg=d["identity"]["mass_kg"],assessment=verdict))
    feasible = [r for r in rows if r["assessment"]["passed"] is True]
    mass = min((r["mass_kg"] for r in feasible),default=None)
    ties = sorted((r for r in feasible if r["mass_kg"]==mass),
                  key=lambda r:(POLICIES.index(r["policy"]),r["wall_mm"]))
    body = dict(development_sha256=archive.digest(development),caps=CAPS,candidates=rows,
                tied=[(r["wall_mm"],r["policy"]) for r in ties],selected=(ties[0] if ties else None))
    return dict(body=body,sha256=archive.digest(body))


def score(receipt, target):
    b=receipt["body"]
    if archive.digest(b)!=receipt["sha256"]:
        raise ValueError("Changed sealed selection")
    dev = {(r["wall_mm"],r["policy"]):r for r in b["candidates"]}
    seen = {}
    evaluations = []
    for d in target:
        old = dev[d["wall_mm"],d["policy"]]
        if (old["model"]!=d["model"] or old["release"]!=d["release"] or old["arm_sha256"]!=d["identity"]["arm_sha256"]
                or set(d["cells"])!=set(TARGETS)):
            raise ValueError("Mismatched split or design/policy")
        cells = {t:assess(c) for t,c in d["cells"].items()}
        for t,v in cells.items():
            h=v["trace"]
            if h and (any(h==r["assessment"]["trace"] for r in dev.values())
                      or seen.setdefault(h,(d["wall_mm"],t))!=(d["wall_mm"],t)):
                raise ValueError("Trace reused across evidence groups")
        evaluations.append(dict(wall_mm=d["wall_mm"],policy=d["policy"],cells=cells,
                                passed_count=sum(c["passed"] is True for c in cells.values()),denominator=len(TARGETS)))
    return dict(candidates=evaluations,unique_target_runs=len(seen))


def report():
    data=archive.read(archive.ROOT,SOURCE)["evidence"]
    receipt=seal(project(data,["ejector"]))
    target=score(receipt,project(data,TARGETS))
    return dict(schema="daedalus.ejector_policy_tie_transfer.v1",sources=dict([SOURCE]),receipt=receipt,target=target,
                scope="Retrospective held-out lattice family, including all three registered conditions, "
                "shared design releases and simulator. Minimum mass among ejector passes, fixed frozen-first tie break. "
                "Policy-alias traces count once per physical execution. Withheld dynamics remain unknown. No hardware or retraining.")


if __name__=="__main__":
    print(json.dumps(report(),sort_keys=True,indent=2,allow_nan=False))
