"""Package actual commissioned wall episodes and compare their constrained design choices."""
import argparse
import json
import math
from pathlib import Path
from . import embodiment_focus_ladder_thick_replay as thick

source = thick.source
SHA = "03b23cff9130b7c7a3e9c16368be73035076960f0b54acadfc380f92385e23e7"
CONTROL_SHA = "d5043a498e85bd917a05fb16a1092525ebdf0aef3116965ad638b6557fa74c9e"
ARCHIVE = thick.ARCHIVE.with_name("embodiment-focus-ladder-wall-decision-v1.json")


def state_digest(row):
    return source.digest({k:row[k] for k in thick.rail.STATE})


def phase(run):
    if run is None:
        return None
    if source.digest(run["trace"])!=run["trace_sha256"]:
        raise ValueError("Phase trace mismatch")
    return dict(trace_sha256=run["trace_sha256"],start_sha256=state_digest(run["trace"][0]),
                terminal_sha256=state_digest(run["trace"][-1]),checks=run["checks"],
                reference_sha256=run["source_reference_sha256"],peak_requested_nm=run["peak_requested_nm"],
                stress_pa=run["stress_pa"],displacement_m=run["displacement_m"],min_gap_mm=run["min_gap_mm"])


def episode(design,mass,move,hold,release_sha,legs):
    motion,settling=phase(move),phase(hold)
    if settling and (not motion or motion["terminal_sha256"]!=settling["start_sha256"]):
        raise ValueError("Broken commissioning handoff")
    if release_sha and (not settling or settling["terminal_sha256"]!=release_sha or
                        not all(settling["checks"].values()) or not all(motion["checks"][k] for k in thick.commissioning.MOTION_GATES)):
        raise ValueError("Invalid commissioning release")
    state=release_sha
    marks=[]
    for leg in legs:
        actual=source.digest(leg["start"]) if leg["start"] else None
        if actual!=state:
            raise ValueError("Broken task handoff")
        outcome=leg["outcome"]
        run=outcome["run"] if outcome else None
        end=None
        if run:
            if source.digest(run["trace"])!=run["trace_sha256"] or state_digest(run["trace"][0])!=actual:
                raise ValueError("Wrong task trace or initial state")
            end=state_digest(run["trace"][-1])
        if leg["status"]=="passed" and (not run or not all(x is True for x in run["checks"].values())):
            raise ValueError("Task pass without verified run")
        marks.append(dict(status=leg["status"],goal_m=leg["goal_m"],deadline_s=leg["deadline_s"],
                          start_sha256=actual,terminal_sha256=end,trace_sha256=run["trace_sha256"] if run else None,
                          command=outcome["decision"] if outcome else None,checks=run["checks"] if run else None,
                          peak_requested_nm=run["peak_requested_nm"] if run else None,stress_pa=run["stress_pa"] if run else None,
                          displacement_m=run["displacement_m"] if run else None,tracking_error_m=run["terminal_error_m"] if run else None,
                          min_gap_mm=run["min_gap_mm"] if run else None))
        state=end if leg["status"]=="passed" else None
    return dict(design_sha256=design,combined_mass_kg=mass,release_sha256=release_sha,
                movement=motion,hold=settling,marks=marks)


def assess(e,b):
    if set(b)!={"mass_kg","requested_torque_nm","stress_pa"} or not all(math.isfinite(v) and v>0 for v in b.values()):
        raise ValueError("Expected positive finite mass, torque and stress caps")
    reasons=[]
    missing=[]
    mass_margin=b["mass_kg"]-e["combined_mass_kg"]
    if mass_margin<0:
        reasons.append("mass")
    if not e["release_sha256"]:
        reasons.append("not_released")
    margins=[]
    if len(e["marks"])!=2:
        missing.append("two_required_marks")
    for i,m in enumerate(e["marks"],1):
        row={}
        if m["status"]!="passed":
            reasons.append(f"mark_{i}_{m['status']}")
        for field,cap in (("peak_requested_nm","requested_torque_nm"),("stress_pa","stress_pa")):
            value=m[field]
            row[cap]=None if value is None or not math.isfinite(value) else b[cap]-value
            if row[cap] is None:
                missing.append(f"mark_{i}_{cap}")
            elif row[cap]<0:
                reasons.append(f"mark_{i}_{cap}")
        margins.append(row)
    return dict(status="ineligible" if reasons else "unassessed" if missing else "eligible",reasons=reasons,missing=missing,
                required_marks=2,observed_marks=sum(m["trace_sha256"] is not None for m in e["marks"]),
                mass_margin_kg=mass_margin,mark_margins=margins)


def decide(episodes,budgets):
    assessments={w:assess(e,budgets) for w,e in episodes.items()}
    vectors={w:(e["combined_mass_kg"],max(m["peak_requested_nm"] for m in e["marks"]),max(m["stress_pa"] for m in e["marks"]))
             for w,e in episodes.items() if assessments[w]["status"]=="eligible"}
    frontier=sorted(w for w,v in vectors.items() if not any(all(a<=b for a,b in zip(u,v)) and any(a<b for a,b in zip(u,v))
                                                               for u in vectors.values()))
    return dict(budgets=budgets,scores=assessments,pareto=frontier,
                lightest_choice=min(frontier,key=lambda w:(vectors[w][0],w),default=None))


def export():
    pin=source.radial.previous.pinned
    new=pin(thick.ARCHIVE,SHA)
    baseline=pin(thick.ladder.ARCHIVE,new["nominal_replay_sha256"])
    protocol=pin(thick.ladder.PROTOCOL,new["protocol_sha256"])
    control=pin(ARCHIVE.with_name("embodiment-lateral-rotor-commission-v1.json"),CONTROL_SHA)
    old=baseline["task"]["cases"][new["part"]]
    if (old["commissioning_traces"]!=[control[k]["trace_sha256"] for k in ("movement","hold")]
            or baseline["policy_sha256"]!=new["policy_sha256"] or baseline["task"]["task_sha256"]!=new["task_sha256"]
            or baseline["protocol_sha256"]!=new["protocol_sha256"] or baseline["limits"]!=new["limits"]):
        raise ValueError("Incompatible baseline and transfer")
    pairs={"3.5":episode(baseline["design_sha256"],old["mass_kg"],control["movement"],control["hold"],old["start_sha256"],old["modes"]["adapted"]["legs"]),
           "3.6":episode(new["properties"]["design_sha256"],new["mass_kg"],new["movement"],new["hold"],new["release_sha256"],new["legs"])}
    a,b=pairs.values()
    for name in ("movement","hold"):
        if a[name] and b[name] and all(x[name]["checks"]["completed"] for x in (a,b)) and a[name]["reference_sha256"]!=b[name]["reference_sha256"]:
            raise ValueError("Different preparation references")
    if (a["movement"]["start_sha256"]!=b["movement"]["start_sha256"] or any(
        [m["goal_m"] for m in e["marks"]]!=baseline["task"]["goals_m"] for e in pairs.values())):
        raise ValueError("Different commissioning seed or targets")
    budgets={n:r["budgets"] for n,r in protocol["scenarios"].items()}
    budgets["ten_percent_stress_reserve"]=dict(budgets["registered"],stress_pa=90000.)
    return dict(schema="daedalus.embodiment.focus_ladder_wall_decision.v1",role="retrospective_design_screen",
                source_sha256={"nominal":new["nominal_replay_sha256"],"thicker":SHA,"nominal_commissioning":CONTROL_SHA},
                protocol_sha256=new["protocol_sha256"],task_sha256=new["task_sha256"],drive=new["part"],payload_kg=protocol["payload_kg"],
                frozen_policy_sha256=new["policy_sha256"],folded_seed_sha256=a["movement"]["start_sha256"],
                physical_limits=new["limits"],episodes=pairs,decisions={n:decide(pairs,v) for n,v in budgets.items()})


def encoded(data):
    return json.dumps(data,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n"


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--validate",type=Path)
    args=parser.parse_args()
    result=export()
    if args.validate:
        if encoded(json.loads(args.validate.read_bytes()))!=encoded(result):
            raise ValueError("Export differs from pinned episodes or decisions")
        print("Validated two wall episodes and six budget decisions.")
    else:
        print(encoded(result),end="")
