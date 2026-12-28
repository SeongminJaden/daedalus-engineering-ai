"""Complete the low-preload opposite-sector index from the achieved first-knot state."""
import json
from types import SimpleNamespace

from . import embodiment_connector_loaded_commission
from . import embodiment_annular_opposite_first as first

w = first.w
SOURCE = ("embodiment-annular-opposite-first-v1.json",
          "a426324649d1fde5cbb0253a4aedaf07eb94f373b2be3f4c0749f2af2a9eb707")


def qualified(c):
    r = c["run"]
    checks, end = w.arc.advance(r, c["start"], c["target_q_rad"], c["caps"], c["design"]["mass_kg"])
    rms = w.repeat.rms([r])
    checks.update(sampled_arc=c["sampled_path"]["max_arc_distance_m"] <= c["arc_cap_m"],
                  shoulder_rms=rms[1] <= c["shoulder_rms_cap_nm"])
    if (checks != c["checks"] or rms != c["phase_rms_nm"] or c["passed"] != all(checks.values())
            or w.repeat.returning.accounting.state(r["trace"][-1]) != c["achieved_terminal"]
            or c["eligible_handoff"] != (end if all(checks.values()) else None)):
        raise ValueError("Changed first-knot handoff or checks")
    return c["eligible_handoff"]


def report(root=w.io.ROOT):
    refs = (SOURCE, first.SOURCE, first.ik.SOURCE)
    c, static, registration = [w.io.read(root,*ref) for ref in refs]
    plan = registration["registration"]
    if (any(c["sources"][n] != h for n,h in refs[1:]) or w.io.digest(plan) != first.ik.SEAL
            or c["design"] != plan["design"] or c["sweep_rad"] != plan["sweep_rad"]
            or c["build_factors"] != plan["builds"]["low_preload"] or c["sensor_estimate_nm"] != .304
            or c["nominal_spring"] != plan["nominal_spring"] or c["caps"] != plan["caps"]
            or c["target_q_rad"] != static["rows"][0]["ik"]["retarget_q_rad"]):
        raise ValueError("Incompatible predecessor, section or spring")
    state = qualified(c)
    arms = w.arc.arms
    enc = arms.loaded.enc
    src, dowel = enc.cam.seq.prior.replay.source, enc.cam.seq.prior.static.dowel
    nominal,prep = map(arms.io.pinned,(arms.loaded.source.AK70,src.parent.PREP))
    geo,bc = dowel.sim.source.transfer.wall,dowel.sim.source.radial.bc
    arm = geo.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),nominal["plan"]["section_mm"])
    if geo.properties(arm)["design_sha256"] != c["design"]["arm_sha256"] or prep["limits"] != plan["limits"]:
        raise ValueError("Changed physical arm or limits")
    stock = dowel.sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    spring = w.route.prior.previous.Spring(*c["nominal_spring"], *c["build_factors"])
    hook = SimpleNamespace(nominal=lambda q:c["sensor_estimate_nm"]-spring.stiffness*q, actual=spring.actual)
    runs = [c["run"]]
    rows = []
    for knot in static["rows"][1:]:
        row = dict(knot=knot["knot"],goal_m=knot["goal_m"],status="blocked_predecessor",run=None)
        rows.append(row)
        if state is None:
            continue
        if (knot["status"] != "static_pass" or knot["goal_m"] != plan["xyz_boundaries_m"][knot["knot"]]
                or knot["seed_q_rad"] != state["reference_q_rad"]):
            raise ValueError("Unqualified target or changed carried reference")
        target = knot["ik"]["retarget_q_rad"]
        run = enc.route.drain.loaded.timed.prior.mass_plant.movement(arm,arm,stock,state,target,knot["goal_m"],16,
                    c["design"]["inertia_kg_m2"],prep,mass=plan["payload_kg"],shoulder_spring=hook)
        runs.append(run)
        checks,end = w.arc.advance(run,state,target,plan["caps"],c["design"]["mass_kg"])
        path = w.arc.measured(arm,[run],plan["center_m"],plan["radius_m"],plan["start_rad"],plan["sweep_rad"])
        rms = w.repeat.rms([run])
        checks.update(sampled_arc=path["max_arc_distance_m"] <= plan["arc_cap_m"],
                      shoulder_rms=rms[1] <= plan["shoulder_rms_cap_nm"])
        passed = all(checks.values())
        row.update(start=state,run=run,target_q_rad=target,checks=checks,phase_rms_nm=rms,sampled_path=path,
                   predecessor_trace_sha256=runs[-2]["trace_sha256"],status="passed" if passed else "failed")
        state = end if passed else None
    ticks = sum(r["trace"][-1]["tick"] for r in runs)
    rms = w.repeat.rms(runs)
    path = w.arc.measured(arm,runs,plan["center_m"],plan["radius_m"],plan["start_rad"],plan["sweep_rad"])
    passed = state is not None and ticks==64 and rms[1]<=plan["shoulder_rms_cap_nm"]
    return dict(schema="daedalus.annular-opposite-index.v1",sources=dict((*refs,arms.loaded.source.AK70,src.parent.PREP)),
                registration_sha256=first.ik.SEAL,design=c["design"],first_trace_sha256=c["run"]["trace_sha256"],
                build_factors=c["build_factors"],sensor_estimate_nm=c["sensor_estimate_nm"],sweep_rad=c["sweep_rad"],
                limits=c["limits"],caps=c["caps"],arc_cap_m=c["arc_cap_m"],shoulder_rms_cap_nm=c["shoulder_rms_cap_nm"],
                suffix=rows,observed_ticks=ticks,observed_rms_nm=rms,full_index_rms_nm=rms if ticks==64 else None,
                sampled_path=path,passed=passed,eligible_handoff=state if passed else None,
                achieved_terminal=w.repeat.returning.accounting.state(runs[-1]["trace"][-1]),
                scope="First index only. RMS uses applied motor commands. Arc distances use controller samples. "
                      "Return, repeat, six-second duty and other calibration readings remain unassessed.")


if __name__ == "__main__":
    print(json.dumps(report(),sort_keys=True,indent=2,allow_nan=False))
