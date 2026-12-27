"""Fail-closed relay reinitialization and offline initial-state sensitivity after one fixed return."""
import math
import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_indicator_return_attribution as study

io,cap,sim=study.io,study.cap,study.sim
PARENT=("embodiment-indicator-return-attribution-v1.json","598f362afd21293b4060cc5e84a39569565fb891ded1b0656c5c3a3ba837f9f6")
RELAY=study.one.prior.RELAY
GATES=("completed","unclipped","stock","stress_pa","displacement_m","tracking","terminal_joint","terminal_speed",
       "requested_cap","stress_cap","mass_cap","shoulder_peak")


def authorize(checks,trace_complete,state,target,*,same_execution_contract=False):
    missing=[k for k in GATES if type(checks.get(k)) is not bool]
    failed=[k for k in GATES if checks.get(k) is False]
    for name,sample in (("achieved_state",state),("required_state",target)):
        if not isinstance(sample,dict) or any(not isinstance(sample.get(k),list) or len(sample[k])!=6 or
                any(type(v) not in (int,float) or not math.isfinite(v) for v in sample[k]) for k in study.one.prior.STATE):
            missing.append(name)
    allow=trace_complete is True and not missing and not failed
    return dict(status="authorized" if allow else "withheld",failed=failed,missing=missing,trace_complete=trace_complete,
                reinitialize_from=state if allow else None,archived_execution_reusable=allow and same_execution_contract is True and state==target)


def audit():
    old=io.pinned(PARENT)
    relay=io.pinned(RELAY)
    p,r=old["protocol"],old["run"]
    expected=old["assessment"]
    if io.digest(p)!=old["protocol_sha256"] or r is None:
        raise ValueError("No authenticated protocol and return")
    a=study.one.prior.assess(r,p["start"],p["target"],p)
    if (io.digest(a)!=io.digest(expected) or abs(max(s["stress_pa"] for s in r["beam"])-r["stress_pa"])>1e-6):
        raise ValueError("Return gate or beam witness mismatch")
    complete=r["stop"] is None and len(r["trace"])==p["ticks"]+1 and r["trace"][-1]["tick"]==p["ticks"]
    authorization=authorize(a["checks"],complete,a["final"],p["target"])
    rr,=[row for row in relay["rows"] if row["start"]["identity"]==p["identity"]]
    execution=rr["run"]
    first=execution["trace"][0]
    archived=study.one.prior.state(first)
    if (archived!=p["target"] or io.digest(execution["trace"])!=p["next_trace"] or
            rr["assessment"]["trace_sha256"]!=p["next_trace"]):
        raise ValueError("Different archived successor")
    bc,geo=sim.source.radial.bc,sim.source.transfer.wall
    arm=geo.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),(40,80,3.60))
    if geo.properties(arm)["design_sha256"]!=p["identity"]["arm_sha256"]:
        raise ValueError("Changed plant")
    j=next(i for i,j in enumerate(arm.actuated_joints()) if j.name=="j2_shoulder")
    solve=cap.loaded.payload.plant(j,p["identity"]["inertia_kg_m2"],p["payload_kg"])
    tau=first["command"]["applied_nm"]
    goal=np.array(rr["assessment"]["goal_m"])
    def snapshot(state):
        q,v=map(np.array,(state["q_rad"],state["qd_rad_s"]))
        tool=forward_kinematics(arm,q).tool_position()
        return dict(state_sha256=io.digest(state),tool_m=tool.tolist(),request_delta_m=(goal-tool).tolist(),
                    counterfactual_qdd_rad_s2=solve(arm,q,v,np.array(tau),2700.).tolist())
    actual,control=snapshot(a["final"]),snapshot(archived)
    exposures=[s for s in r["beam"] if s["stress_pa"]>p["caps"]["stress_pa"]]
    return dict(schema="daedalus.relay_release_authorization.v1",sources=dict((PARENT,RELAY)),
                identity=p["identity"],goal_m=goal.tolist(),authorization=authorization,
                scenario_stress_limit_pa=p["caps"]["stress_pa"],stress_exceedance_pa=r["stress_pa"]-p["caps"]["stress_pa"],
                offending_ticks=sorted({s["tick"] for s in exposures}),peak=max(r["beam"],key=lambda s:s["stress_pa"]),
                diagnostic=dict(archived=control,achieved=actual,held_applied_nm=tau,
                    request_change_m=math.dist(actual["request_delta_m"],control["request_delta_m"]),
                    max_abs_qdd_change_rad_s2=max(abs(x-y) for x,y in zip(actual["counterfactual_qdd_rad_s2"],
                                                                         control["counterfactual_qdd_rad_s2"],strict=True))),
                successor=dict(action=None,ik=None,run=None,task_passed=None),
                scope="Offline single-instant comparison holding the archived first applied torque fixed; no policy query, "
                      "integration, or assertion of what the feedback controller would actually command.")


if __name__=="__main__":
    print(io.io.prior.encoded(audit()),end="")
