"""Second opposite-sector index from the achieved return, with six-second duty."""
import json
from types import SimpleNamespace

from . import embodiment_connector_loaded_commission
from . import embodiment_annular_opposite_return as returning

w = returning.w
SOURCE = ("embodiment-annular-opposite-return-v1.json",
          "62e52e6a425fc0710125a834e88e2412984d301f7a0642e26ea31d581d636df1")


def return_handoff(ret, index, first):
    state, runs = returning.prefix(index,first)
    if state is None or ret["status"] != "passed":
        return None, runs
    run = ret["run"]
    w.arc.arms.loaded.enc.comparison.verify_trace(run,state)
    actual = w.repeat.returning.accounting.state(run["trace"][-1])
    gates = w.arc.arms.loaded.choice.panel.GATES | {"return_shoulder_rms","cumulative_shoulder_rms"}
    if (set(ret["checks"])!=gates or not all(ret["checks"].values()) or ret["start"]!=state
            or ret["predecessor_trace_sha256"]!=runs[-1]["trace_sha256"] or actual!=ret["achieved_terminal"]
            or actual!=ret["eligible_handoff"] or actual["reference_q_rad"]!=first["start"]["reference_q_rad"]
            or run["trace"][-1]["tick"]!=64 or w.repeat.rms([run])!=ret["observed_return_rms_nm"]
            or w.repeat.rms(runs+[run])!=ret["four_second_rms_nm"]
            or max(ret["observed_return_rms_nm"][1],ret["four_second_rms_nm"][1])>ret["shoulder_rms_cap_nm"]):
        raise ValueError("Invalid return handoff or duty")
    return actual, runs+[run]


def commands(run):
    trace = run["trace"]
    if (not trace or any(row["tick"]!=i for i,row in enumerate(trace))
            or trace[-1]["command"] is not None or any(row["command"] is None for row in trace[:-1])):
        raise ValueError("Incomplete motor command sequence")
    return len(trace)-1


def report(root=w.io.ROOT):
    refs=(SOURCE,returning.SOURCE,returning.outward.SOURCE,returning.outward.first.ik.SOURCE)
    ret,index,first,registered=[w.io.read(root,*ref) for ref in refs]
    plan=registered["registration"]
    if (any(ret["sources"][n]!=h for n,h in refs[1:]) or w.io.digest(plan)!=ret["registration_sha256"]
            or ret["design"]!=plan["design"] or ret["build_factors"]!=plan["builds"]["low_preload"]
            or ret["sensor_estimate_nm"]!=.304 or ret["caps"]!=plan["caps"] or ret["limits"]!=plan["limits"]):
        raise ValueError("Return and task lineage mismatch")
    state,prefix=return_handoff(ret,index,first)
    result=dict(schema="daedalus.annular-opposite-repeat.v1",sources=dict(refs),registration_sha256=ret["registration_sha256"],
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
    hook=SimpleNamespace(nominal=lambda q:.304-spring.stiffness*q,actual=spring.actual)
    runs=[]
    segments=[]
    donor_rows=[first,*index["suffix"]]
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
