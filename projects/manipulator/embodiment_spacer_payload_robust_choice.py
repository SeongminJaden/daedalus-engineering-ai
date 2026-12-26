"""Select a fixed controller/forearm pair over observed disjoint-spacer payload episodes."""
import hashlib
import json
import math

from . import embodiment_triangular_fixture_decision as fixture

ARCHIVE=fixture.DIRECTORY/"embodiment-spacer-payload-robust-choice-v1.json"
PINS={
    "spacer-disjoint-pair":"f10b4ae93abb1d8c4afc3d5576ff5818d722b300437af719ce7f41f705c3a8b1",
    "spacer-disjoint-payload":"6c345fbf22f9d7a18f07453ebf28694a9914f6f0ea2e5b8e94275a6c560c3d92",
    "stepped-gravity-correction":"e7372da5a2a9ab7dbe5bbf2af2fa224940ea1a3cdc48789368b44ef0131aecad",
    "rivet-loaded-commission":"bcf0c8f6252d7bb415bfefca7333e676997febe7b5e7c3501c6cd9daab2813c2",
    "stepped-wall-tolerance":"1bc377dfb7d07eaa4e8c5244468ee9ead6bf8390d9db8b384917539de83ff7a2",
}
MOTION={"completed","stock","unclipped","stress_pa","displacement_m"}
MARK=MOTION|{"tracking"}
HOLD=MARK|{"terminal_joint","terminal_speed"}
PHASES=("movement","hold","mark_1","mark_2")
REGISTERED=dict(stress_pa=100000.,requested_nm=4.,deadline_s=3.5)
CONTEXTS={"registered":REGISTERED,"stress_reserve":dict(REGISTERED,stress_pa=95000.),
          "torque_reserve":dict(REGISTERED,requested_nm=3.70)}


def load(name):
    raw=(fixture.DIRECTORY/f"embodiment-{name}-v1.json").read_bytes()
    if hashlib.sha256(raw).hexdigest()!=PINS[name]:
        raise ValueError("Source digest mismatch: "+name)
    return json.loads(raw)


def phase(run,start,ticks,gates):
    if run is None:
        return dict(status="unobserved",metrics=None),None
    trace=run["trace"]
    state=lambda r:{k:r[k] for k in ("q_rad","qd_rad_s","reference_q_rad")}
    if (state(trace[0])!=start or run["ticks"]!=ticks or fixture.digest(trace)!=run["trace_sha256"]
        or (run["checks"]["completed"] and trace[-1]["time_s"]!=ticks/32)):
        raise ValueError("Broken achieved-state, trace or clock identity")
    failed=sorted(g for g in gates if not run["checks"][g])
    return dict(status="failed" if failed else "passed",failed_gates=failed,trace_sha256=run["trace_sha256"],
                metrics=dict(stress_pa=run["stress_pa"],requested_nm=run["peak_requested_nm"],
                             observed_s=trace[-1]["time_s"],gap_mm=run["min_gap_mm"],
                             displacement_m=run["displacement_m"],endpoint_error_m=trace[-1]["error_m"])),None if failed else state(trace[-1])


def episodes(low,high,prep_light,prep_nominal,props):
    if (high["baseline_sha256"]!=PINS["spacer-disjoint-pair"] or low["corrected_release_sha256"]!=PINS["stepped-gravity-correction"]
        or low["nominal_commission_sha256"]!=PINS["rivet-loaded-commission"] or high["fixture_seal"]!=low["pre_inference_seal_sha256"]
        or high["goals_mm"]!=low["task"]["goals_mm"] or high["policy_sha256"]!=low["model_sha256"]
        or high["bank_sha256"]!=low["exclusions_sha256"] or high["limits"]!=low["limits"]
        or high["controller_model_sha256"]!=low["controller_model_sha256"] or high["test_payload_kg"]!=.2
        or high["control_payload_kg"]!=low["payload_kg"] or low["payload_kg"]!=.15
        or set(low["task_gates"])!=MARK or high["task_ticks"]!=[16,16] or high["commissioning_ticks"]!=[64,16]):
        raise ValueError("Incompatible payload controls")
    result={}
    for wall in ("3.9","4.0"):
        prop=props["gauges"]["4.0"]["variants"][wall]
        light=low["outcomes"][wall]
        heavy=high["outcomes"][wall]
        if light["design_sha256"]!=heavy["design_sha256"] or light["design_sha256"]!=prop["geometry_sha256"]:
            raise ValueError("Different physical design")
        loads={}
        for grams,task,prep in [("150",light,prep_light if wall=="3.9" else prep_nominal["cases"][wall]),("200",heavy,heavy)]:
            rows={}
            state=high["folded_start"]
            for name,ticks,gates in [("movement",64,MOTION),("hold",16,HOLD)]:
                rows[name],state=phase(prep[name],state,ticks,gates)
            if state!=task["release"]:
                raise ValueError("Failed release identity")
            for i,(goal,leg) in enumerate(zip(high["goals_mm"],task["legs"],strict=True)):
                if leg["start"]!=state or leg["goal_m"]!=[v/1000 for v in goal]:
                    raise ValueError("Goal or state changed")
                row,state=phase(leg["run"],state,16,MARK)
                if leg["run"] and (row["status"]!=leg["status"] or set(leg["gates"])!=MARK):
                    raise ValueError("Invalid task gate verdict")
                row["status"]=leg["status"]
                rows[PHASES[2+i]]=row
            loads[grams]=rows
        result[wall]=dict(design_sha256=prop["geometry_sha256"],mass_kg=prop["mass_kg"],loads=loads)
    return result


def select(designs,loads,caps):
    scores={}
    for wall,d in designs.items():
        missing=[]; failures=[]; witnesses={}; peaks={}; times={}
        for grams in loads:
            phases=d["loads"].get(str(grams),{})
            elapsed=0.
            for name in PHASES:
                key=f"{grams}g/{name}"
                row=phases.get(name)
                if row is None or row["metrics"] is None:
                    missing.append(key)
                    continue
                if row["status"]!="passed":
                    failures.append(key+"/"+row["status"])
                elapsed+=row["metrics"]["observed_s"]
                for metric in ("stress_pa","requested_nm"):
                    value=row["metrics"].get(metric)
                    if value is None or not math.isfinite(value):
                        missing.append(key+"/"+metric)
                    elif metric not in peaks or value>peaks[metric]:
                        peaks[metric]=value;witnesses[metric]=key
            times[str(grams)]=elapsed if all(phases.get(k,{}).get("status")=="passed" for k in PHASES) else None
        failures.extend(k for k,v in peaks.items() if v>caps[k])
        if any(t is not None and t>caps["deadline_s"] for t in times.values()):
            failures.append("deadline_s")
        scores[wall]=dict(status="failed" if failures else "unknown" if missing else "feasible",
                          failures=failures,missing=missing,observed_peaks=peaks,witnesses=witnesses,elapsed_s=times)
    eligible=[w for w,s in scores.items() if s["status"]=="feasible"]
    choice=min(eligible,key=lambda w:(designs[w]["mass_kg"],max(scores[w]["elapsed_s"].values()),w),default=None)
    return dict(required_payloads_g=loads,caps=caps,scores=scores,eligible=eligible,choice=choice)


def audit():
    low,high,light,nominal,props=[load(k) for k in PINS]
    designs=episodes(low,high,light,nominal,props)
    return dict(schema="daedalus.spacer_payload_robust_choice.v1",sources=PINS,policy_sha256=low["model_sha256"],
                goals_mm=high["goals_mm"],limits=high["limits"],designs=designs,
                contexts={k:dict(baseline_150g=select(designs,[150],caps),robust=select(designs,[150,200],caps))
                          for k,caps in CONTEXTS.items()},unobserved_load_control=select(designs,[150,200,250],REGISTERED))


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
