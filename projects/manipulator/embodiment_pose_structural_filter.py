"""Screen archived forearm root normal stress and free-end deflection at three TCP loads.

Limits are independent caller-supplied scenario inputs. A known exceedance excludes
a design even when another limit is absent. Passing requires both limits at all
three modeled loads. No material strength or continuous payload range is inferred.
"""
import argparse
import json
import math
from . import embodiment_demo_pose_midload as mid

SOURCE="embodiment-demo-pose-midload-v1.json"
SHA="a2f11dc4191817edda1aabf376577b1eb1d13443a36992ea5436b9b812c14a1b"


def screen(stress_limit_pa=None,deflection_limit_m=None):
    limits=dict(peak_root_stress_pa=stress_limit_pa,peak_tip_deflection_m=deflection_limit_m)
    if any(v is not None and (type(v) not in (float,int) or not math.isfinite(v) or v<0) for v in limits.values()):
        raise ValueError("Supply finite nonnegative limits or omit them")
    src=mid.wall.payload.load(SOURCE,SHA)
    parent=mid.wall.payload.load(mid.PARENT,mid.SHA)
    cases=[]
    for c in src["cases"]:
        loads=[]
        for mass in (0.,.125,.25):
            if mass==.125:
                values=c["objective_values"]
                trace=c["samples_sha256"]
            else:
                group=next(g for g in parent["groups"] if g["payload_kg"]==mass)
                old=next(r for r in group["candidates"] if r["design_sha256"]==c["design_sha256"])
                link=next(e for e in c["endpoint_controls"] if e["payload_kg"]==mass)
                values=old["objective_values"]
                trace=old["structural_load_trace_sha256"]
                if (trace!=link["structural_load_trace_sha256"] or values!=link["objective_values"]
                        or old["source_joint_records_sha256"]!=c["source_joint_records_sha256"]):
                    raise ValueError("Unmatched endpoint control")
            demands=dict(zip(limits,values[3:5],strict=True))
            checks={k:None if v is None else demands[k]<=v for k,v in limits.items()}
            loads.append(dict(payload_kg=mass,trace_sha256=trace,demands=demands,checks=checks))
        verdicts=[v for row in loads for v in row["checks"].values()]
        status="excluded" if False in verdicts else "unassessed" if None in verdicts else "passes_scenario"
        cases.append(dict(design_sha256=c["design_sha256"],change_m=c["change_m"],wall_mm=c["wall_mm"],
                          joint_records_sha256=c["source_joint_records_sha256"],loads=loads,status=status))
    return dict(schema="daedalus.pose_structural_filter.v1",scope=__doc__,sources={SOURCE:SHA,**src["sources"]},
                demo_id=src["demo_id"],split=src["split"],knots_sha256=src["knots_sha256"],limits=limits,cases=cases)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--stress-limit-pa",type=float)
    cli.add_argument("--deflection-limit-m",type=float)
    args=cli.parse_args()
    print(json.dumps(screen(args.stress_limit_pa,args.deflection_limit_m),sort_keys=True,indent=2,allow_nan=False))
