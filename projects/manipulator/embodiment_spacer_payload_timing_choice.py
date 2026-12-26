"""Select wall and duration from four measured 200 g commissioning-to-mark episodes."""
import hashlib
import json
import math

from . import embodiment_spacer_payload_robust_choice as prior

ARCHIVE=prior.fixture.DIRECTORY/"embodiment-spacer-payload-timing-choice-v1.json"
HIGH="spacer-disjoint-payload"
SLOW="spacer-payload-20tick"
MASS="stepped-wall-tolerance"
PINS={HIGH:prior.PINS[HIGH],SLOW:"d32b2be3c5cffdd2276234459fdb393f2a5ac0adbe5c82a4ad591bd15507fbf5",MASS:prior.PINS[MASS]}
ROSTER=tuple(f"{wall}/{ticks}" for wall in ("3.9","4.0") for ticks in (16,20))


def load(name):
    raw=(prior.fixture.DIRECTORY/f"embodiment-{name}-v1.json").read_bytes()
    if hashlib.sha256(raw).hexdigest()!=PINS[name]:
        raise ValueError("Source digest mismatch: "+name)
    return json.loads(raw)


def bind(base,slow,masses):
    if (slow["source_sha256"]!=PINS[HIGH] or slow["fixture_seal"]!=base["fixture_seal"]
        or slow["policy_sha256"]!=base["policy_sha256"] or slow["goals_mm"]!=base["goals_mm"]
        or slow["bank_sha256"]!=base["bank_sha256"] or slow["limits"]!=base["limits"]
        or slow["payload_kg"]!=base["test_payload_kg"] or slow["payload_kg"]!=.2
        or (slow["controller_hz"],slow["plant_hz"])!=(32,256)):
        raise ValueError("Changed task/controller/payload protocol")
    options={}
    for wall in ("3.9","4.0"):
        base_case=base["outcomes"][wall]
        comparison=slow["outcomes"][wall]
        prop=masses["gauges"]["4.0"]["variants"][wall]
        if not prop["geometry_sha256"]==base_case["design_sha256"]==comparison["design_sha256"]:
            raise ValueError("Mass/plant identity mismatch")
        phases={}
        state=base["folded_start"]
        for name,ticks,gates in [("movement",64,prior.MOTION),("hold",16,prior.HOLD)]:
            phases[name],state=prior.phase(base_case[name],state,ticks,gates)
        if state!=base_case["release"] or prior.fixture.digest(state)!=comparison["release_sha256"]:
            raise ValueError("Release mismatch")
        for ticks,legs,summary in [(16,base_case["legs"],comparison["control16"]),(20,comparison["legs"],comparison["trial20"])]:
            state=base_case["release"]
            rows=dict(phases)
            for i,(leg,goal) in enumerate(zip(legs,base["goals_mm"],strict=True)):
                if leg["goal_m"]!=[x/1000 for x in goal] or leg["start"]!=state:
                    raise ValueError("Discontinuous task handoff")
                run=leg["run"]
                row,state=prior.phase(run,state,ticks,prior.MARK)
                if run and (set(leg["gates"])!=prior.MARK or any(leg["gates"][g]!=run["checks"][g] for g in prior.MARK)
                            or leg["status"]!=row["status"]):
                    raise ValueError("Contradictory physical gates")
                row["status"]=leg["status"]
                rows[f"mark_{i+1}"]=row
            if [r["trace_sha256"] for r in rows.values() if r["metrics"] is not None]!=summary["traces"]:
                raise ValueError("Stored phase trace mismatch")
            options[f"{wall}/{ticks}"]=dict(wall_mm=float(wall),ticks=ticks,mass_kg=prop["mass_kg"],
                design_sha256=prop["geometry_sha256"],release_sha256=comparison["release_sha256"],phases=rows)
    return options


def decide(options,caps):
    results={}
    for key in ROSTER:
        option=options.get(key,{})
        failed=[]; missing=[]; peaks={}; witnesses={}
        elapsed=0.
        complete=True
        mass=option.get("mass_kg")
        if mass is None or not math.isfinite(mass):
            missing.append("mass_kg")
        for name in prior.PHASES:
            row=option.get("phases",{}).get(name)
            metrics=row and row.get("metrics")
            if not metrics:
                missing.append(name)
                complete=False
                continue
            if row["status"]!="passed":
                failed.append(name+"/"+row["status"])
                complete=False
            seconds=metrics.get("observed_s")
            if seconds is None or not math.isfinite(seconds):
                missing.append(name+"/time")
                complete=False
            else:
                elapsed+=seconds
            for metric in ("stress_pa","requested_nm"):
                value=metrics.get(metric)
                if value is None or not math.isfinite(value):
                    missing.append(name+"/"+metric)
                elif metric not in peaks or value>peaks[metric]:
                    peaks[metric]=value
                    witnesses[metric]=name
        margins={k:caps[k]-v for k,v in peaks.items()}
        margins["deadline_s"]=caps["deadline_s"]-elapsed if complete else None
        failed.extend(k for k,v in margins.items() if v is not None and v<0)
        results[key]=dict(status="failed" if failed else "unknown" if missing else "feasible",failed=failed,
                          missing=missing,observed_peaks=peaks,witnesses=witnesses,margins=margins,
                          elapsed_s=elapsed if complete else None)
    eligible=[k for k,r in results.items() if r["status"]=="feasible"]
    unknown=[k for k,r in results.items() if r["status"]=="unknown"]
    choice=min(eligible,key=lambda k:(options[k]["mass_kg"],results[k]["elapsed_s"],k),default=None)
    return dict(caps=caps,scores=results,eligible=eligible,unknown=unknown,choice=choice,
                status="selected_observed" if choice else "unknown" if unknown else "no_feasible_option")


def audit():
    base,slow,props=(load(name) for name in (HIGH,SLOW,MASS))
    options=bind(base,slow,props)
    contexts={}
    for deadline in (3.5,3.75):
        for name,stress,torque in [("registered",100000.,4.),("stress_reserve",95000.,4.),("torque_reserve",100000.,3.70),("joint_reserves",95000.,3.70)]:
            caps=dict(deadline_s=deadline,stress_pa=stress,requested_nm=torque)
            contexts[f"{name}/{deadline:.2f}s"]=decide(options,caps)
    return dict(schema="daedalus.spacer_payload_timing_choice.v1",sources=PINS,payload_kg=.2,
                release_time_basis="from folded rest",goals_mm=base["goals_mm"],policy_sha256=base["policy_sha256"],
                fixture_seal=base["fixture_seal"],limits=base["limits"],options=options,contexts=contexts)


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
