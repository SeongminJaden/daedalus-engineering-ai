"""Seal a two-mark plan before assessing the distinct third fixture from its actual handoff."""
import json
from . import embodiment_precedence_design_search as search

archive = search.archive
PREFIX = ("embodiment-precedence-design-search-v1.json","0ed320a57b6601d3cee7bf9e7670ed0d8a314b1185496100203d7becc3e2c34d")
NEXT = ("embodiment-micrometer-strip-transfer-v1.json","1f9b8f59fd0fd283f8ba80b18273437631f9737c675c9b92a4347245ef7031f8")


def seal(plans, orders, stress, torque):
    decision = search.choose(plans,orders,4,stress,torque)
    ix = decision["selected_plan"]
    plan = plans[ix] if ix is not None else None
    body = dict(selection=decision,plan=plan,prefix_source=PREFIX)
    return dict(body=body,sha256=archive.digest(body))


def transfer(receipt, doc):
    body = receipt["body"]
    if receipt["sha256"]!=archive.digest(body):
        raise ValueError("Altered prefix decision")
    plan = body["plan"]
    if plan is None:
        return dict(status="abstained_before_transfer", measured=None)
    protocol = doc["protocol"]
    if (archive.digest(protocol)!=doc["protocol_sha256"] or protocol["rates_hz"]!=[32,256] or
            protocol["ticks"]!=64 or protocol["payload_kg"]!=.15):
        raise ValueError("Changed continuation protocol")
    if plan["method"]!="combined_entry_isotropic_suffix" or plan["model"]!=protocol["models"][1]:
        return dict(status="unobserved_strategy", measured=None)
    matches=[(r,h) for r,h in zip(doc["rows"],protocol["predecessor_traces"],strict=True)
             if r["start"]["identity"]["arm_sha256"]==plan["arm"] and h==plan["legs"][-1]["trace"]]
    if not matches:
        return dict(status="unobserved_handoff", measured=None)
    (row,predecessor),=matches
    method=row["methods"]["isotropic"]
    if method["execution"] is None:
        return dict(status=method["status"],measured=None)
    witness=row["executions"][method["execution"]]
    run=witness["run"]
    if run is None:
        return dict(status=witness["status"],measured=None)
    trace=run["trace"]
    target=protocol["selected_goal_m"]
    start={k:trace[0][k] for k in ("q_rad","qd_rad_s","reference_q_rad")}
    if (row["start"]!=witness["start"] or archive.digest(start)!=row["start"]["release_sha256"]
            or archive.digest(trace)!=run["trace_sha256"] or run["trace_sha256"]!=witness["assessment"]["trace_sha256"]
            or witness["assessment"]["goal_m"]!=target or witness["action"]["command_m"]!=method["action"]["command_m"]
            or witness["assessment"]["passed"]!=method["physical_passed"]):
        raise ValueError("Continuation witness mismatch")
    passed=run["stop"] is None and all(run["checks"].values()) and trace[-1]["tick"]==64
    if passed!=method["physical_passed"]:
        raise ValueError("Physical outcome differs from gates")
    measured=dict(torque_nm=run["peak_requested_nm"],stress_pa=run["stress_pa"],tracking_m=trace[-1]["error_m"])
    margins=dict(torque_nm=body["selection"]["torque_cap_nm"]-measured["torque_nm"],
                 stress_pa=body["selection"]["stress_cap_pa"]-measured["stress_pa"])
    status="failed_physical_gate" if not passed else "failed_reserve" if min(margins.values())<0 else "passed"
    return dict(status=status,physical_passed=passed,measured=measured,margins=margins,goal_m=target,
                predecessor_trace=predecessor,release=row["start"]["release_sha256"],trace=run["trace_sha256"],
                achieved_task_time_s=4+trace[-1]["time_s"])


def report():
    prefix=archive.read(archive.ROOT,PREFIX)
    receipts={name:seal(prefix["plans"],orders,stress,torque) for name,orders,stress,torque in (
        ("registered",search.ORDERS,92000.,3.7),("stress_reserve",search.ORDERS,91500.,3.7),
        ("joint_reserve",search.ORDERS,91500.,3.58),("mandatory_high_first",search.ORDERS[:1],92000.,3.7))}
    target=archive.read(archive.ROOT,NEXT)
    return dict(schema="daedalus.precedence_continuation_transfer.v1",sources=dict((PREFIX,NEXT)),
                contexts={k:dict(receipt=v,continuation=transfer(v,target)) for k,v in receipts.items()},
                scope="Retrospective fixture holdout within one synthetic sequence. Selection sees two prefix legs only. "
                "The third fixture and joint-reserve context were previously studied. No fresh validation, new fitting, "
                "independent initialization, reset or hardware qualification. All contexts share the same two suffix runs.")


if __name__=="__main__":
    print(json.dumps(report(),sort_keys=True,indent=2,allow_nan=False))
