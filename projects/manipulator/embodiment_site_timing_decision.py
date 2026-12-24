"""Compare only the three observed short-arm feedback executions under explicit budgets."""
import argparse
import hashlib
import json
import math
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]/"docs/physical_ai"
PINS={"embodiment-detour-site-via-timed-v1.json":"35578c271625a0405f2f563053db3559e9aefba6e933535e4fa070e2e0987af5",
      "embodiment-detour-site-fold-retime-v1.json":"d7f1951cbf10c51e01eea5bc5c33255de3e84393036537df4f8082a084526564"}
ARCHIVE=ROOT/"embodiment-site-timing-decision-v1.json"
FIELDS=("completion_s","goal_error_m","requested_nm","squared_torque_nm2_s","stress_pa","displacement_m","clipped_updates")
LIMITS=dict(completion_s=3.,goal_error_m=.001,requested_nm=4.,squared_torque_nm2_s=50.,
            stress_pa=100000.,displacement_m=.5e-6,clipped_updates=0)


def observed(root=ROOT):
    sources=[]
    for file,digest in PINS.items():
        raw=(root/file).read_bytes()
        if hashlib.sha256(raw).hexdigest()!=digest:
            raise ValueError(f"Source digest mismatch: {file}")
        sources.append(json.loads(raw))
    fast,slow=sources
    fast_file,slow_file=PINS
    direct,fold=fast["runs"]
    if ([direct["name"],fold["name"]]!=["direct","wrist_fold_one"] or slow["control_sha256"]!=PINS[fast_file] or
        any(fast[k]!=slow[k] for k in ("design_sha256","goal_m","target_id","payload_kg","limits","controller_hz","plant_hz","kp","kd")) or
        slow["knots"]!=fold["knots"] or slow["control"]["reference_sha256"]!=fold["reference_sha256"] or
        slow["control"]["metrics"]!=fold["metrics"]):
        raise ValueError("Mismatched design, task, policy-derived source or timing control")
    rows=[]
    for name,src,record,file in (("direct_2s",fast,direct,fast_file),("fold_2s",fast,fold,fast_file),
                                 ("fold_3s",slow,slow,slow_file)):
        run=record["run"]
        trace=run["trace"]
        completed=run["completed"]
        cmds=[r["command"] for r in trace if r["command"]]
        metric=record["metrics"]
        old=trace[64] if len(trace)>64 and trace[64]["time_s"]==2. else None
        values=dict(completion_s=src["deadline_s"] if completed else None,goal_error_m=metric["error_m"],
                    requested_nm=metric["peak_requested_nm"],squared_torque_nm2_s=math.fsum(
                        t*t for c in cmds for t in c["applied_nm"])/src["controller_hz"] if completed else None,
                    stress_pa=metric["peaks"]["stress_pa"]["stress_pa"],
                    displacement_m=metric["peaks"]["displacement_m"]["displacement_m"],clipped_updates=metric["clips"])
        rows.append(dict(name=name,source_sha256=PINS[file],reference_sha256=record["reference_sha256"],
                         scheduled_completion_s=src["deadline_s"],goal_error_at_2s_m=old["task_error_m"] if old else None,
                         completed=completed,stock_clear=record["checks"]["sampled_stock_clear"],values=values))
    return dict(design_sha256=fast["design_sha256"],goal_m=fast["goal_m"],target_id=fast["target_id"],payload_kg=fast["payload_kg"],
                hardware_qualification=None,continuous_clearance=None,candidates=rows)


def decide(evidence,budgets):
    if set(budgets)!=set(FIELDS):
        raise ValueError("Every budget key is required; use null when unavailable")
    for k,v in budgets.items():
        if v is not None and (type(v) not in (int,float) or not math.isfinite(v) or v<0 or (k=="clipped_updates" and int(v)!=v)):
            raise ValueError(f"Invalid budget: {k}")
    outcomes=[]
    for row in evidence["candidates"]:
        failures,missing=[],[]
        for k in FIELDS:
            v,limit=row["values"].get(k),budgets[k]
            if v is None or limit is None:
                missing.append(k)
            elif v>limit:
                failures.append(k)
        for k in ("completed","stock_clear"):
            if row.get(k) is None:
                missing.append(k)
            elif not row[k]:
                failures.append(k)
        status="rejected" if failures else "unassessed" if missing else "eligible"
        outcomes.append(dict(name=row["name"],status=status,failed=failures,unassessed=missing))
    return dict(budgets=budgets,outcomes=outcomes,eligible=[x["name"] for x in outcomes if x["status"]=="eligible"])


def report(budgets=None):
    evidence=observed()
    scenarios={"query":budgets} if budgets is not None else {
        "original_deadline":dict(LIMITS,completion_s=2.),"relaxed_deadline":LIMITS,
        "relaxed_deadline_tighter_effort":dict(LIMITS,squared_torque_nm2_s=40.)}
    return dict(schema="daedalus.site_timing_decision.v1",sources=PINS,evidence=evidence,
                scenarios={k:decide(evidence,v) for k,v in scenarios.items()})


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--budgets",type=Path,help="JSON object of inclusive upper bounds")
    args=parser.parse_args()
    print(json.dumps(report(json.loads(args.budgets.read_bytes()) if args.budgets else None),indent=2,sort_keys=True,allow_nan=False))
