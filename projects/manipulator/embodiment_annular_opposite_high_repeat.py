"""Second positive-sector index on the high-preload build from its achieved return."""
import json
from types import SimpleNamespace

from . import embodiment_connector_loaded_commission
from . import embodiment_annular_opposite_high_return as returning

w = returning.w
commands = returning.repeat.commands
SOURCE = ("embodiment-annular-opposite-high-return-v1.json",
          "c7aae89ed714a0deacd94ad526216398e888e6f0399d107d6212b08c764339fa")


def return_handoff(ret, out):
    state, runs = returning.prefix(out)
    if state is None or ret["status"] != "passed":
        return None, runs
    run = ret["run"]
    w.arc.arms.loaded.enc.comparison.verify_trace(run,state)
    actual = w.repeat.returning.accounting.state(run["trace"][-1])
    caps = out["caps"]
    checks = {k:v for k,v in run["checks"].items() if k not in ("terminal_joint","terminal_speed")}
    checks.update(mass=out["design"]["mass_kg"]<=caps["mass_kg"],torque_budget=run["peak_requested_nm"]<=caps["requested_torque_nm"],
                  stress_budget=run["stress_pa"]<=caps["stress_pa"])
    if set(checks)!=w.arc.arms.loaded.choice.panel.GATES:
        raise ValueError("Changed physical gates")
    rms=w.repeat.rms([run])
    total=w.repeat.rms(runs+[run])
    checks.update(return_shoulder_rms=rms[1]<=out["shoulder_rms_cap_nm"],
                  cumulative_shoulder_rms=total[1]<=out["shoulder_rms_cap_nm"])
    if (checks!=ret["checks"] or not all(checks.values()) or ret["start"]!=state
            or ret["predecessor_trace_sha256"]!=runs[-1]["trace_sha256"] or ret["achieved_terminal"]!=actual
            or ret["eligible_handoff"]!=actual or actual["reference_q_rad"]!=out["segments"][0]["start"]["reference_q_rad"]
            or commands(run)!=64 or run["source_reference_sha256"]!=ret["low_reference_sha256"]
            or rms!=ret["observed_return_rms_nm"] or total!=ret["observed_cumulative_rms_nm"] or total!=ret["four_second_rms_nm"]):
        raise ValueError("Unverified high-build return or cumulative duty")
    return actual,runs+[run]


def report(root=w.io.ROOT):
    refs=(SOURCE,returning.SOURCE,returning.high.returning.outward.first.ik.SOURCE)
    ret,out,registration=[w.io.read(root,*ref) for ref in refs]
    plan=registration["registration"]
    if (any(ret["sources"][n]!=h for n,h in refs[1:]) or w.io.digest(plan)!=ret["registration_sha256"]
            or any(ret[k]!=plan[k] for k in ("design","caps","limits","payload_kg","nominal_spring","shoulder_rms_cap_nm"))
            or ret["build_factors"]!=plan["builds"]["high_preload"] or ret["sensor_estimate_nm"]!=.336):
        raise ValueError("High-build return and task lineage mismatch")
    state,prefix=return_handoff(ret,out)
    result=dict(schema="daedalus.annular-opposite-high-repeat.v1",sources=dict(refs),registration_sha256=ret["registration_sha256"],
                design=ret["design"],build_factors=ret["build_factors"],sensor_estimate_nm=ret["sensor_estimate_nm"],
                caps=plan["caps"],limits=plan["limits"],arc_cap_m=plan["arc_cap_m"],shoulder_rms_cap_nm=plan["shoulder_rms_cap_nm"],
                payload_kg=plan["payload_kg"],scope="One opposite-sector index, direct return, and repeated index from the "
                "actual return endpoint. Six-second duty uses applied motor commands, excluding setup.")
    if state is None:
        return dict(result,status="blocked_predecessor",segments=None,six_second_rms_nm=None)
    arms=w.arc.arms
    enc=arms.loaded.enc
    src,dowel=enc.cam.seq.prior.replay.source,enc.cam.seq.prior.static.dowel
    nominal,prep=map(arms.io.pinned,(arms.loaded.source.AK70,src.parent.PREP))
    result["sources"].update((arms.loaded.source.AK70,src.parent.PREP))
    geo,bc=dowel.sim.source.transfer.wall,dowel.sim.source.radial.bc
    arm=geo.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),nominal["plan"]["section_mm"])
    if geo.properties(arm)["design_sha256"]!=plan["design"]["arm_sha256"] or prep["limits"]!=plan["limits"]:
        raise ValueError("Changed physical assembly or limits")
    stock=dowel.sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    spring=w.route.prior.previous.Spring(*plan["nominal_spring"],*ret["build_factors"])
    hook=SimpleNamespace(nominal=lambda q:ret["sensor_estimate_nm"]-spring.stiffness*q,actual=spring.actual)
    runs=[]
    segments=[]
    donor_rows=out["segments"]
    for i,donor in enumerate(donor_rows,1):
        row=dict(knot=i,goal_m=donor["goal_m"],target_q_rad=donor["target_q_rad"],status="blocked_predecessor",run=None)
        segments.append(row)
        if state is None:
            continue
        if row["goal_m"]!=plan["xyz_boundaries_m"][i] or state["reference_q_rad"]!=donor["start"]["reference_q_rad"]:
            raise ValueError("Changed repeated joint reference")
        run=enc.route.drain.loaded.timed.prior.mass_plant.movement(arm,arm,stock,state,row["target_q_rad"],
            row["goal_m"],16,plan["design"]["inertia_kg_m2"],prep,mass=plan["payload_kg"],shoulder_spring=hook)
        checks,end=w.arc.advance(run,state,row["target_q_rad"],plan["caps"],plan["design"]["mass_kg"])
        if run["checks"]["completed"] and run["source_reference_sha256"]!=donor["run"]["source_reference_sha256"]:
            raise ValueError("Repeated command clock or reference changed")
        path=w.arc.measured(arm,[run],plan["center_m"],plan["radius_m"],plan["start_rad"],plan["sweep_rad"])
        rms=w.repeat.rms([run])
        checks.update(sampled_arc=path["max_arc_distance_m"]<=plan["arc_cap_m"],shoulder_rms=rms[1]<=plan["shoulder_rms_cap_nm"])
        row.update(start=state,run=run,checks=checks,sampled_path=path,phase_rms_nm=rms,
                   predecessor_trace_sha256=(runs or prefix)[-1]["trace_sha256"],status="passed" if all(checks.values()) else "failed")
        state=end if all(checks.values()) else None
        runs.append(run)
    all_runs=prefix+runs
    ticks=sum(map(commands,all_runs))
    rms=w.repeat.rms(all_runs)
    phase=w.repeat.rms(runs)
    passed=state is not None and ticks==192 and max(phase[1],rms[1])<=plan["shoulder_rms_cap_nm"]
    return dict(result,status="passed" if passed else "failed",segments=segments,observed_ticks=ticks,
                observed_repeat_rms_nm=phase,observed_cumulative_rms_nm=rms,six_second_rms_nm=rms if ticks==192 else None,
                terminal=w.repeat.returning.accounting.state(runs[-1]["trace"][-1]),eligible_terminal=state if passed else None,
                trace_ids=[r["trace_sha256"] for r in all_runs],command_counts=[commands(r) for r in all_runs])


if __name__=="__main__":
    print(json.dumps(report(),sort_keys=True,indent=2,allow_nan=False))
