"""Score six archived 24-tick marks per gauge, retaining fixture splits and missing outcomes."""
import hashlib
import json
from pathlib import Path

DIRECTORY = Path(__file__).resolve().parents[2] / "docs/physical_ai"
ARCHIVE = DIRECTORY / "embodiment-triangular-fixture-decision-v1.json"
PINS = {
    "triangular-plate-validation": "6145bd35d0aca2ec5c7179ed0cf5de7ea53062fda2082b157dda809271b3008a",
    "triangular-gauge-choice": "28fbc4f53ba87285d69494dfbfee240bfe3627a98325c258a409d44f026d1c63",
    "triangular-commissioned-gauge": "999b33b995a9da7c86d3a17894a30ad161f472b348a4ce84e73b6f795333f8ce",
    "raised-triangle-transfer": "9bc2881fa9eeca2af1e33a7df2c2ef252e7188ed82da6cef4d09beccae65fc54",
}
# Combined forearm-plus-drive mass (kg), requested torque (N m), stress (Pa).
SCENARIOS = {"registered": (1.35,4.,100000.), "mass_reserve": (1.30,4.,100000.),
             "torque_reserve": (1.35,3.5,100000.), "stress_reserve": (1.35,4.,87000.),
             "combined_reserves": (1.30,3.5,87000.)}
WALLS = ("3.5","4.0")
FIXTURES = ("triangular","raised")
OBJECTIVES = ("mass_kg","peak_requested_nm","stress_pa")


def digest(data):
    return hashlib.sha256(json.dumps(data,sort_keys=True,separators=(",",":")).encode()).hexdigest()


def load(name):
    data=(DIRECTORY/f"embodiment-{name}-v1.json").read_bytes()
    if hashlib.sha256(data).hexdigest()!=PINS[name]:
        raise ValueError(f"Changed source: {name}")
    return json.loads(data)


def mark(goal,state,status,run,gates):
    result=dict(goal_m=goal,status=status,trace_sha256=None,gates=gates,metrics=None)
    if run is None:
        if status=="passed":
            raise ValueError("Passing mark lacks a trace")
        return result
    trace=run["trace"]
    if (digest(trace)!=run["trace_sha256"] or any(trace[0][k]!=v for k,v in state.items())
            or run["ticks"]!=24 or not gates or any(run["checks"][k]!=v for k,v in gates.items())
            or (status=="passed")!=all(gates.values())):
        raise ValueError("Invalid trace, clock or gate verdict")
    result.update(trace_sha256=run["trace_sha256"],metrics=dict(peak_requested_nm=run["peak_requested_nm"],
        stress_pa=run["stress_pa"],displacement_m=run["displacement_m"],gap_mm=run["min_gap_mm"],
        error_m=trace[-1]["error_m"],clipped_commands=run["clipped_commands"]))
    return result


def score(design,fixtures,caps):
    failed=[]
    missing=[]
    observed=[]
    for fixture in fixtures:
        for i in range(3):
            key=f"{fixture}/{i}"
            row=design["fixtures"][fixture].get(str(i))
            if row is None:
                missing.append(key)
                continue
            if row["status"]!="passed":
                failed.append(key+"/"+row["status"])
            if row["metrics"] is None:
                missing.append(key)
                continue
            observed.append((key,row["metrics"]))
    mass=design["mass_kg"]
    peaks={"mass_kg":mass}
    witnesses={}
    for metric in OBJECTIVES[1:]:
        witness=max(observed,key=lambda p:p[1][metric],default=None)
        peaks[metric]=witness[1][metric] if witness else None
        witnesses[metric]=witness[0] if witness else None
    margins={k:limit-peaks[k] if peaks[k] is not None else None for k,limit in zip(OBJECTIVES,caps)}
    failed.extend(k for k,m in margins.items() if m is not None and m<0)
    return dict(status="failed" if failed else "unassessed" if missing else "passed",
                required=3*len(fixtures),observed=len(observed),missing=missing,failures=failed,
                observed_peaks=peaks,witnesses=witnesses,margins=margins)


def decision(results):
    eligible=[w for w,r in results.items() if r["status"]=="passed"]
    def dominates(a,b):
        x,y=(results[w]["observed_peaks"] for w in (a,b))
        return all(x[k]<=y[k] for k in OBJECTIVES) and any(x[k]<y[k] for k in OBJECTIVES)
    front=[w for w in eligible if not any(dominates(other,w) for other in eligible)]
    choice=min(front,key=lambda w:(results[w]["observed_peaks"]["mass_kg"],w),default=None)
    return dict(eligible=eligible,frontier=front,minimum_mass_choice=choice)


def audit():
    thin,mass,thick,held=(load(n) for n in PINS)
    if (thin["model_sha256"]!=thick["policy_sha256"] or thin["model_sha256"]!=held["model_sha256"] or
        thin["limits"]!=held["limits"] or thick["limits"]!=held["limits"] or
        thick["task_seal_sha256"]!=thin["seal_sha256"] or thin["development_ticks"]["adapted"]!=24):
        raise ValueError("Policy, task or limits differ")
    designs={}
    for w in WALLS:
        h=held["cases"][w]
        m=mass["gauges"][w]
        start=thin["start_sha256"] if w=="3.5" else digest(thick["achieved_task_start"])
        if start!=h["start_sha256"] or h["design_sha256"]!=m["geometry"]["design_sha256"]:
            raise ValueError("Geometry or achieved release changed")
        fixtures={f:{} for f in FIXTURES}
        for i in range(3):
            site=str(i)
            c=thin["cases"][site]
            ref=thick["cases"][site]
            goal=c["request"]["goal_xyz"]
            if ref["revised"]["goal_m"]!=goal:
                raise ValueError("Unpaired task goal")
            if w=="3.5":
                mode=c["modes"]["adapted"]
                e=c["executions"].get(mode["execution_key"],{})
                r=mark(goal,c["start"],mode["status"]["24"],e.get("extended"),e.get("extended_gates"))
                if r["trace_sha256"]!=ref["donor"]["trace_sha256"]:
                    raise ValueError("Donor trace not matched")
            else:
                row=ref["revised"]
                r=mark(goal,row["start"],row["status"],row["run"],row["gates"])
            fixtures["triangular"][site]=r
            row=h["marks"][i]
            if (row["goal_m"]!=[x/1000 for x in held["spec"]["datums_mm"][i]]
                    or digest(row["start"])!=start):
                raise ValueError("Wrong evaluation datum or start")
            fixtures["raised"][site]=mark(row["goal_m"],row["start"],row["status"],row["run"],row["gates"])
        designs[w]=dict(design_sha256=h["design_sha256"],start_sha256=start,mass_kg=m["combined_mass_kg"],fixtures=fixtures)
    ids=[m["trace_sha256"] for d in designs.values() for f in d["fixtures"].values() for m in f.values() if m["trace_sha256"]]
    if len(ids)!=len(set(ids)):
        raise ValueError("Duplicate execution")
    scenarios={}
    for name,caps in SCENARIOS.items():
        dev=decision({w:score(d,FIXTURES[:1],caps) for w,d in designs.items()})
        choice=dev["minimum_mass_choice"]
        joint={w:score(d,FIXTURES,caps) for w,d in designs.items()}
        scenarios[name]=dict(caps=dict(zip(OBJECTIVES,caps)),development_choice=choice,
            fixed_choice_raised=score(designs[choice],FIXTURES[1:],caps) if choice else None,
            pooled=decision(joint),pooled_scores=joint)
    return dict(schema="daedalus.triangular_fixture_decision.v1",source_sha256=PINS,
        policy_sha256=held["model_sha256"],original_limits=held["limits"],task_seals=[thin["seal_sha256"],held["seal_sha256"]],
        designs=designs,scenarios=scenarios,split="retrospective decision; raised was held out at execution")


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
