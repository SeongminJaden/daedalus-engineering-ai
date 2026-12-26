"""Screen a finite visit roster with explicit time budgets for missing return motions."""
import math
from . import embodiment_station_joint_work as work

io=work.cover.io
WORK=("embodiment-station-joint-work-v1.json","3a841a0e1b1e6af8c63cc3a2a45e18a0c6685b645321d4894cb44a95a3c82cb9")
STATE=("q_rad","qd_rad_s","reference_q_rad")


def phase(run,stored):
    rows=run["trace"]
    if (work.digest(rows)!=run["trace_sha256"] or stored["trace_sha256"]!=run["trace_sha256"]
            or stored["status"]!="observed" or not run["checks"]["completed"] or run["stop"] is not None):
        raise ValueError("Unmatched observed motion")
    m=stored["metrics"]
    dt=m["duration_s"]
    rms=m["axes"][1]["rms_applied_nm"]
    if m["axes"][1]["axis"]!=2:
        raise ValueError("Different shoulder coordinate")
    return dict(trace_sha256=run["trace_sha256"],duration_s=dt,integral_nm2_s=dt*rms*rms,
                peak_nm=max(abs(r["command"]["applied_nm"][1]) for r in rows[:-1]),
                start={k:rows[0][k] for k in STATE},end={k:rows[-1][k] for k in STATE})


def budget(commission,tasks,visits,return_s,rms_cap_nm,peak_cap_nm):
    if (not visits or len(commission)!=2 or any(v not in tasks for v in visits) or
            any(type(v) not in (float,int) or not math.isfinite(v) or v<=0 for v in (return_s,rms_cap_nm,peak_cap_nm))):
        raise ValueError("Invalid visit roster or caps")
    ordered=[*commission,*[tasks[v] for v in visits]]
    missing=[]
    for i,(a,b) in enumerate(zip(ordered,ordered[1:])):
        if a["end"]!=b["start"]:
            if i<2:
                raise ValueError("Commissioning does not release this task")
            missing.append(dict(after_visit=i-1,from_state=work.digest(a["end"]),to_state=work.digest(b["start"])))
    known_s=math.fsum(x["duration_s"] for x in ordered)
    known_i=math.fsum(x["integral_nm2_s"] for x in ordered)
    known_peak=max(x["peak_nm"] for x in ordered)
    gap_s=len(missing)*return_s
    total_s=known_s+gap_s
    remainder=rms_cap_nm**2*total_s-known_i
    if remainder<0 or known_peak>peak_cap_nm:
        status="budget_infeasible"
    elif missing:
        status="unknown_return_motion"
    else:
        status="observed_within_budget"
    return dict(visits=visits,commissioning_count=1,phase_trace_sha256=[x["trace_sha256"] for x in ordered],
                known_s=known_s,allocated_return_s=gap_s,total_s=total_s,known_integral_nm2_s=known_i,
                known_peak_nm=known_peak,rms_lower_nm=math.sqrt(known_i/total_s),rms_cap_nm=rms_cap_nm,
                peak_cap_nm=peak_cap_nm,remaining_integral_nm2_s=remainder,
                max_aggregate_return_rms_nm=min(peak_cap_nm,math.sqrt(remainder/gap_s)) if gap_s and remainder>=0 and known_peak<=peak_cap_nm else None,
                missing_returns=missing,status=status)


def audit(root=io.choice.ROOT):
    archive=io.read(root,WORK)
    reset,relay=[io.read(root,ref) for ref in (work.cover.RESET,work.cover.RELAY)]
    traces=archive["unique_traces"]
    results=[]
    for a,b in zip(reset["rows"],relay["rows"],strict=True):
        runs=[a["phases"][n]["run"] for n in ("movement","hold")]+[a["result"]["run"],b["run"]]
        phases=[phase(r,traces[r["trace_sha256"]]) for r in runs]
        if a["identity"]!=b["start"]["identity"] or any(not d["assessment"]["passed"] for d in (a["result"],b)):
            raise ValueError("Different drive or failed source task")
        tasks=dict(zip(("indicator","relay"),phases[2:],strict=True))
        reports={}
        for batch in (1,2,4):
            visits=(["indicator","relay"]*2)[:batch]
            for cap in (3.30,3.50):
                reports[f"{batch}_visits_{cap:.2f}Nm"]=budget(phases[:2],tasks,visits,.25,cap,3.70)
        results.append(dict(identity=a["identity"],wall_mm=a["wall_mm"],reports=reports))
    return dict(schema="daedalus.shoulder_duty_budget.v1",sources=dict((WORK,work.cover.RESET,work.cover.RELAY)),
                rows=results,scope="Illustrative joint-side budgets. Visits repeat archived motion only conditionally "
                "on restoring the exact achieved release in 0.25 s. Missing returns have unknown motion and peak torque. "
                "The lower bound assumes zero return torque for arithmetic only. No thermal or electrical ratings inferred.")


if __name__=="__main__":
    print(io.choice.encoded(audit()),end="")
