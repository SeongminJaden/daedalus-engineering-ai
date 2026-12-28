"""Matched 64-command station return from the high-preload outward terminal."""
import json
from types import SimpleNamespace

from . import embodiment_connector_loaded_commission
from . import embodiment_annular_opposite_high as high
from . import embodiment_annular_opposite_repeat as repeat

w = high.w
SOURCE = ("embodiment-annular-opposite-high-v1.json",
          "6f240389acaf3d8a31abf47eb87c037be20f4cacaae1808e3c85060d9b1c24af")


def prefix(out):
    if not out["passed"]:
        return None, []
    segments = out["segments"]
    if len(segments)!=4 or w.io.digest(segments[0]["start"])!=out["start_sha256"]:
        raise ValueError("Incorrect outward release or roster")
    state = segments[0]["start"]
    runs = []
    for i,row in enumerate(segments,1):
        run = row["run"]
        if (row["knot"]!=i or row["status"]!="passed" or row["start"]!=state or repeat.commands(run)!=16
                or row["predecessor_trace_sha256"]!=(runs[-1]["trace_sha256"] if runs else None)
                or row["control_reference_sha256"]!=run["source_reference_sha256"]):
            raise ValueError("Changed outward handoff or reference")
        checks,state=w.arc.advance(run,state,row["target_q_rad"],out["caps"],out["design"]["mass_kg"])
        rms=w.repeat.rms([run])
        checks.update(sampled_arc=row["sampled_path"]["max_arc_distance_m"]<=out["arc_cap_m"],
                      shoulder_rms=rms[1]<=out["shoulder_rms_cap_nm"])
        if checks!=row["checks"] or not all(checks.values()) or rms!=row["phase_rms_nm"]:
            raise ValueError("Changed outward gate")
        runs.append(run)
    rms=w.repeat.rms(runs)
    if (rms!=out["full_index_rms_nm"] or rms[1]>out["shoulder_rms_cap_nm"] or state!=out["eligible_handoff"]
            or state!=out["achieved_terminal"] or out["observed_ticks"]!=64):
        raise ValueError("Changed outward terminal or duty")
    return state,runs


def report(root=w.io.ROOT):
    refs=(SOURCE,repeat.SOURCE,high.returning.outward.first.ik.SOURCE)
    out,control,reg=[w.io.read(root,*ref) for ref in refs]
    plan=reg["registration"]
    if (w.io.digest(plan)!=out["registration_sha256"] or out["registration_sha256"]!=control["registration_sha256"]
            or out["build_factors"]!=plan["builds"]["high_preload"] or out["sensor_estimate_nm"]!=.336
            or control["status"]!="passed" or control["ticks"]!=64 or out["design"]!=control["design"]
            or any(out[k]!=control[k] for k in ("payload_kg","caps","limits","nominal_spring","shoulder_rms_cap_nm"))):
        raise ValueError("Unmatched high build or low return protocol")
    start,runs=prefix(out)
    record=dict(schema="daedalus.annular-opposite-high-return.v1",sources=dict(refs),registration_sha256=out["registration_sha256"],
                design=out["design"],build_factors=out["build_factors"],sensor_estimate_nm=out["sensor_estimate_nm"],
                nominal_spring=out["nominal_spring"],payload_kg=plan["payload_kg"],limits=plan["limits"],caps=plan["caps"],
                goal_m=control["goal_m"],target_q_rad=control["target_q_rad"],ticks=64,shoulder_rms_cap_nm=plan["shoulder_rms_cap_nm"],
                low_reference_sha256=control["run"]["source_reference_sha256"],six_second_rms_nm=None,
                scope="One simulated high-preload direct return from the achieved fourth knot. Four-second "
                      "duty includes the outward index. The repeated index remains unassessed.")
    if start is None:
        return dict(record,status="blocked_index",run=None,eligible_handoff=None)
    if start["reference_q_rad"]!=control["start"]["reference_q_rad"]:
        raise ValueError("Changed return starting reference")
    arms=w.arc.arms
    enc=arms.loaded.enc
    src,dowel=enc.cam.seq.prior.replay.source,enc.cam.seq.prior.static.dowel
    nominal,prep=map(arms.io.pinned,(arms.loaded.source.AK70,src.parent.PREP))
    record["sources"].update((arms.loaded.source.AK70,src.parent.PREP))
    geo,bc=dowel.sim.source.transfer.wall,dowel.sim.source.radial.bc
    arm=geo.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),nominal["plan"]["section_mm"])
    if geo.properties(arm)["design_sha256"]!=out["design"]["arm_sha256"] or prep["limits"]!=out["limits"]:
        raise ValueError("Changed assembly or controller limits")
    stock=dowel.sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    spring=w.route.prior.previous.Spring(*out["nominal_spring"],*out["build_factors"])
    hook=SimpleNamespace(nominal=lambda q:out["sensor_estimate_nm"]-spring.stiffness*q,actual=spring.actual)
    run=enc.route.drain.loaded.timed.prior.mass_plant.movement(arm,arm,stock,start,control["target_q_rad"],control["goal_m"],
            64,out["design"]["inertia_kg_m2"],prep,mass=out["payload_kg"],shoulder_spring=hook)
    enc.comparison.verify_trace(run,start)
    ticks=repeat.commands(run)
    actual=w.repeat.returning.accounting.state(run["trace"][-1])
    if run["checks"]["completed"] and (ticks!=64 or run["source_reference_sha256"]!=record["low_reference_sha256"]
                                       or actual["reference_q_rad"]!=control["achieved_terminal"]["reference_q_rad"]):
        raise ValueError("Changed return command schedule")
    checks={k:v for k,v in run["checks"].items() if k not in ("terminal_joint","terminal_speed")}
    caps=plan["caps"]
    checks.update(mass=out["design"]["mass_kg"]<=caps["mass_kg"],torque_budget=run["peak_requested_nm"]<=caps["requested_torque_nm"],
                  stress_budget=run["stress_pa"]<=caps["stress_pa"])
    if set(checks)!=arms.loaded.choice.panel.GATES:
        raise ValueError("Changed physical checks")
    phase=w.repeat.rms([run])
    cumulative=w.repeat.rms(runs+[run])
    checks.update(return_shoulder_rms=phase[1]<=out["shoulder_rms_cap_nm"],
                  cumulative_shoulder_rms=cumulative[1]<=out["shoulder_rms_cap_nm"])
    passed=all(checks.values())
    return dict(record,status="passed" if passed else "failed",run=run,start=start,
                predecessor_trace_sha256=runs[-1]["trace_sha256"],checks=checks,achieved_terminal=actual,
                eligible_handoff=actual if passed else None,observed_return_rms_nm=phase,observed_cumulative_rms_nm=cumulative,
                four_second_rms_nm=cumulative if ticks==64 else None,observed_command_count=64+ticks)


if __name__=="__main__":
    print(json.dumps(report(),indent=2,sort_keys=True,allow_nan=False))
