"""Bound fixed-policy autonomous task coverage on two archived synthetic fixtures."""
import hashlib
import json
import math

from . import embodiment_indicator_tolerance_dataset as dataset

choice = dataset.choice
DATA = ("embodiment-indicator-tolerance-dataset-v1.json",
        "8f7ee5f16cde181a46fbd8a712a5a45036cc36c94dbb31a019cecd1aa453582f")
PLUNGER = ("embodiment-cap-plunger-transfer-v1.json",
           "1dba2158e5a36966aede5278e5667e1cb26343aef9cec1807bcc3b6f0d1bfdef")


def read(root, ref):
    raw = (root/ref[0]).read_bytes()
    if hashlib.sha256(raw).hexdigest() != ref[1]:
        raise ValueError("Changed evidence " + ref[0])
    return json.loads(raw)


def evidence(root):
    data = read(root, DATA)
    target = read(root, PLUNGER)
    p = target["protocol"]
    rows = {r["design_input"]["nominal_wall_mm"]:r for r in data["rows"]
            if r["design_input"]["wall_offset_um"] == 0}
    mid = rows["3.60"]["outcome"]
    if (not dataset.validate(data,root) or choice.digest(p) != target["protocol_sha256"] or
            mid["actual_identity"] != p["identity"] or mid["release_sha256"] != p["release_sha256"] or
            data["task"]["policy_sha256"] != p["model_sha256"] or data["task"]["payload_kg"] != p["payload_kg"] or
            data["task"]["rates_hz"] != p["rates_hz"] or target["action"]["status"] != "abstained" or
            target["action"]["command_m"] is not None or target["run"] is not None or target["assessment"]["passed"] is not None):
        raise ValueError("Unmatched design, release, policy or abstention")
    return rows, target


def screen(rows,target,deadline_s,minimum_completed,caps):
    if type(minimum_completed) is not int or minimum_completed not in (1,2):
        raise ValueError("Coverage must be one or two tasks")
    if set(caps) != set(choice.CAPS) or any(type(v) not in (float,int) or not math.isfinite(v) or v <= 0
                                           for v in [deadline_s,*caps.values()]):
        raise ValueError("Invalid limits")
    candidates = {}
    for design,row in rows.items():
        y = row["outcome"]
        m = y["metrics"]
        margins = {k:caps[k]-m[k] for k in caps}
        margins["task_s"] = deadline_s-m["task_s"]
        passed = y["original_gates"] and min(margins.values()) >= 0
        indicator = dict(status="observed_pass" if passed else "observed_rejection",
                         qualified=passed, physical_metrics=m,margins=margins,trace_sha256=y["trace_sha256"])
        same = y["actual_identity"] == target["protocol"]["identity"]
        plunger = dict(status="policy_abstained" if same else "unassessed_design",
                       qualified=False if same else None, physical_metrics=None,
                       trace_sha256=None,request_protocol_sha256=target["protocol_sha256"] if same else None)
        lower = int(passed)
        upper = lower + int(not same and margins["mass_kg"] >= 0)
        candidates[design] = dict(indicator=indicator,plunger=plunger,lower=lower,upper=upper,
                                  status="eligible" if lower>=minimum_completed else
                                  "ineligible" if upper<minimum_completed else "unknown")
    eligible = sorted((d for d,c in candidates.items() if c["status"]=="eligible"),
                      key=lambda d:(rows[d]["outcome"]["metrics"]["mass_kg"],d))
    return dict(minimum_completed=minimum_completed,denominator=2,deadline_s=deadline_s,caps=caps,
                candidates=candidates,eligible=eligible,selected=next(iter(eligible),None))


def audit(root=choice.ROOT):
    rows,target = evidence(root)
    cases = {name:screen(rows,target,t,n,choice.CAPS) for name,t,n in
             (("either_2s",2.,1),("both_2s",2.,2),("either_1p5s",1.5,1))}
    return dict(schema="daedalus.indicator_plunger_coverage.v1",sources=dict((DATA,PLUNGER)),
                model_sha256=target["protocol"]["model_sha256"],payload_kg=target["protocol"]["payload_kg"],
                objective="Minimum nominal mass among designs with verified required count of passing tasks.",
                scope="Two reused synthetic tasks with separate starts at commissioning release. "
                      "Times exclude commissioning. Upper coverage counts untested tasks as possible only. "
                      "No policy fitting, simulation or physical imputation.",cases=cases)


if __name__=="__main__":
    print(choice.encoded(audit()),end="")
