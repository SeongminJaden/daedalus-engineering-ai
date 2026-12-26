"""Simulate one authored 250 ms indicator-to-release return on the lighter arm."""
import math
from core.assembly import forward_kinematics
from . import embodiment_relay_cover_transfer as prior
from . import embodiment_shoulder_duty_budget as duty

cap,io,sim=prior.cap,prior.io,prior.sim
BUDGET=("embodiment-shoulder-duty-budget-v1.json","48e7d65deee6629c4481d14c2d77a8af4477e8a792b6f330642a44cae4c3394c")
RELAY=duty.work.cover.RELAY
STATE=duty.STATE


def state(row):
    return {k:row[k] for k in STATE}


def assess(run,start,target,protocol):
    trace=run["trace"]
    if state(trace[0])!=start or io.digest(trace)!=run["trace_sha256"]:
        raise ValueError("Return trace lost incoming state")
    final=state(trace[-1])
    errors={k:max(abs(x-y) for x,y in zip(final[k],target[k],strict=True)) for k in STATE}
    peaks=[abs(row["command"]["applied_nm"][1]) for row in trace if row["command"] is not None]
    summary=duty.work.summarize(run)
    metrics=summary["metrics"]
    checks=dict(run["checks"])
    checks.update(requested_cap=run["peak_requested_nm"]<=protocol["caps"]["requested_torque_nm"],
                  stress_cap=run["stress_pa"]<=protocol["caps"]["stress_pa"],
                  mass_cap=protocol["identity"]["mass_kg"]<=protocol["caps"]["mass_kg"],
                  shoulder_peak=max(peaks)<=protocol["peak_cap_nm"])
    exact=final==target
    duration=metrics["duration_s"] if metrics is not None else None
    rms=metrics["axes"][1]["rms_applied_nm"] if metrics is not None else None
    remaining=(protocol["available_integral_nm2_s"]-duration*rms*rms) if metrics else None
    return dict(final=final,max_state_errors=errors,exact_next_start=exact,checks=checks,
                failed=sorted(k for k,v in checks.items() if v is not True),shoulder_peak_nm=max(peaks),
                shoulder_rms_nm=rms,remaining_integral_nm2_s=remaining,
                archived_relay_reusable=all(checks.values()) and exact)


def audit():
    budget,reset,relay,prep=map(io.pinned,(BUDGET,prior.RESET,RELAY,cap.source.parent.PREP))
    d,=[r for r in reset["rows"] if r["wall_mm"]==3.60]
    ident=d["identity"]
    next_run,=[r["run"] for r in relay["rows"] if r["start"]["identity"]==ident]
    visited=d["result"]
    move=visited["run"]
    limits,selected=reset["protocol"],next(r for r in budget["rows"] if r["identity"]==ident)
    plan=selected["reports"]["4_visits_3.50Nm"]
    if (not visited["assessment"]["passed"] or not next_run["checks"]["completed"] or
            move["trace_sha256"]!=io.digest(move["trace"]) or next_run["trace_sha256"]!=io.digest(next_run["trace"]) or
            plan["phase_trace_sha256"][2:4]!=[move["trace_sha256"],next_run["trace_sha256"]]):
        raise ValueError("Mismatched measured visits")
    start,target=state(move["trace"][-1]),state(next_run["trace"][0])
    gap=plan["missing_returns"][0]
    if (io.digest(start)!=gap["from_state"] or io.digest(target)!=gap["to_state"] or target!=d["release"] or
            plan["allocated_return_s"]/len(plan["missing_returns"])!=.25):
        raise ValueError("Different missing return")
    protocol=dict(sources=dict((BUDGET,prior.RESET,RELAY,cap.source.parent.PREP)),identity=ident,
                  start=start,target=target,start_trace=move["trace_sha256"],next_trace=next_run["trace_sha256"],
                  rates_hz=limits["rates_hz"],ticks=8,payload_kg=limits["load_kg"],limits=limits["limits"],
                  caps=limits["caps"],peak_cap_nm=plan["peak_cap_nm"],available_integral_nm2_s=plan["remaining_integral_nm2_s"],
                  rule="Quintic from carried reference to required next reference; evaluate actual next q, qd and reference.")
    seal=io.digest(protocol)
    bc,geo=sim.source.radial.bc,sim.source.transfer.wall
    arm=geo.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),(40,80,3.60))
    if geo.properties(arm)["design_sha256"]!=ident["arm_sha256"]:
        raise ValueError("Different plant")
    goal=forward_kinematics(arm,target["q_rad"]).tool_position().tolist()
    stock=sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    run=cap.loaded.movement(arm,arm,stock,start,target["reference_q_rad"],goal,8,ident["inertia_kg_m2"],prep,mass=protocol["payload_kg"])
    return dict(schema="daedalus.indicator_return_trial.v1",protocol=protocol,protocol_sha256=seal,run=run,
                assessment=assess(run,start,target,protocol),scope="Authored return controller diagnostic. "
                "No policy inference, no state reset, no relay replay and no assumed values for the remaining two returns.")


if __name__=="__main__":
    print(io.io.prior.encoded(audit()),end="")
