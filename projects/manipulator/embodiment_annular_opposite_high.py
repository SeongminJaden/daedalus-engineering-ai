"""Positive-sector outward replay of the high-preload spring and 0.336 N·m reading."""
import json
from types import SimpleNamespace

from . import embodiment_connector_loaded_commission
from . import embodiment_annular_opposite_return as returning

w = returning.w
HIGH = ("annular-fine-high_preload-0.336.json", "46b66db5dc11db26d5300d4c5d985bca2c89709987bfee363e4e5fc460ffd96b")


def admit(high, first, plan):
    state = high["result"]["phases"]["first_index"]["start"]
    if (high["build"] != "high_preload" or high["estimate_nm"] != "0.336"
            or high["factors"] != plan["builds"]["high_preload"] or high["factors"] != [1.05,.95]
            or high["start_sha256"] != w.io.digest(state) or state != first["start"]
            or high["start_sha256"] != plan["release_sha256"] or first["design"] != plan["design"]
            or high["sources"][w.route.prior.previous.returning.ARC[0]] != w.route.prior.previous.returning.ARC[1]):
        raise ValueError("Unmatched spring calibration, assembly, or initial state")
    return state


def report(root=w.io.ROOT):
    refs=(HIGH,returning.SOURCE,returning.outward.SOURCE,returning.outward.first.ik.SOURCE)
    high,index,first,reg=[w.io.read(root,*r) for r in refs]
    plan=reg["registration"]
    if (w.io.digest(plan)!=returning.outward.first.ik.SEAL or index["registration_sha256"]!=w.io.digest(plan)
            or index["sources"][refs[2][0]]!=refs[2][1] or index["sources"][refs[3][0]]!=refs[3][1]):
        raise ValueError("Changed opposite-sector protocol")
    state=admit(high,first,plan)
    low_end,low_runs=returning.prefix(index,first)
    if low_end is None:
        raise ValueError("Missing matched 64-tick control")
    arms=w.arc.arms
    enc=arms.loaded.enc
    src,dowel=enc.cam.seq.prior.replay.source,enc.cam.seq.prior.static.dowel
    nominal,prep=map(arms.io.pinned,(arms.loaded.source.AK70,src.parent.PREP))
    geo,bc=dowel.sim.source.transfer.wall,dowel.sim.source.radial.bc
    arm=geo.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),nominal["plan"]["section_mm"])
    if geo.properties(arm)["design_sha256"]!=plan["design"]["arm_sha256"] or prep["limits"]!=plan["limits"]:
        raise ValueError("Changed arm or limits")
    stock=dowel.sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    spring=w.route.prior.previous.Spring(*plan["nominal_spring"],*high["factors"])
    estimate=float(high["estimate_nm"])
    hook=SimpleNamespace(nominal=lambda q:estimate-spring.stiffness*q,actual=spring.actual)
    rows=[]
    runs=[]
    for i,(donor,low) in enumerate(zip([first,*index["suffix"]],low_runs,strict=True),1):
        target=donor["target_q_rad"]
        goal=donor["goal_m"]
        row=dict(knot=i,target_q_rad=target,goal_m=goal,status="blocked_predecessor",run=None,
                 control_reference_sha256=low["source_reference_sha256"],control_trace_sha256=low["trace_sha256"])
        rows.append(row)
        if state is None:
            continue
        if goal!=plan["xyz_boundaries_m"][i] or state["reference_q_rad"]!=low["trace"][0]["reference_q_rad"]:
            raise ValueError("Changed Cartesian knot or reference start")
        run=enc.route.drain.loaded.timed.prior.mass_plant.movement(arm,arm,stock,state,target,goal,16,
                plan["design"]["inertia_kg_m2"],prep,mass=plan["payload_kg"],shoulder_spring=hook)
        checks,end=w.arc.advance(run,state,target,plan["caps"],plan["design"]["mass_kg"])
        if checks["completed"] and run["source_reference_sha256"]!=low["source_reference_sha256"]:
            raise ValueError("Changed timed joint references")
        rms=w.repeat.rms([run])
        path=w.arc.measured(arm,[run],plan["center_m"],plan["radius_m"],plan["start_rad"],plan["sweep_rad"])
        checks.update(sampled_arc=path["max_arc_distance_m"]<=plan["arc_cap_m"],
                      shoulder_rms=rms[1]<=plan["shoulder_rms_cap_nm"])
        passed=all(checks.values())
        row.update(status="passed" if passed else "failed",start=state,run=run,checks=checks,phase_rms_nm=rms,
                   sampled_path=path,predecessor_trace_sha256=runs[-1]["trace_sha256"] if runs else None)
        state=end if passed else None
        runs.append(run)
    ticks=sum(r["trace"][-1]["tick"] for r in runs)
    rms=w.repeat.rms(runs)
    passed=state is not None and ticks==64 and rms[1]<=plan["shoulder_rms_cap_nm"]
    return dict(schema="daedalus.annular-opposite-high.v1",sources=dict((*refs,arms.loaded.source.AK70,src.parent.PREP)),
                registration_sha256=index["registration_sha256"],start_sha256=plan["release_sha256"],design=plan["design"],
                build_factors=high["factors"],sensor_estimate_nm=estimate,nominal_spring=plan["nominal_spring"],
                payload_kg=plan["payload_kg"],caps=plan["caps"],limits=plan["limits"],arc_cap_m=plan["arc_cap_m"],
                shoulder_rms_cap_nm=plan["shoulder_rms_cap_nm"],sweep_rad=plan["sweep_rad"],segments=rows,
                observed_ticks=ticks,observed_rms_nm=rms,full_index_rms_nm=rms if ticks==64 else None,
                passed=passed,achieved_terminal=w.repeat.returning.accounting.state(runs[-1]["trace"][-1]),
                eligible_handoff=state if passed else None,six_second_rms_nm=None,
                scope="Shared achieved station release and matched positive-sector reference schedule. "
                      "High-preload simulated build only; return and second index remain unassessed.")


if __name__=="__main__":
    print(json.dumps(report(),sort_keys=True,indent=2,allow_nan=False))
