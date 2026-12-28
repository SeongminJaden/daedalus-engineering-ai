"""First 16-command movement under the sealed opposite-sector geometry."""
import json
import math
from types import SimpleNamespace

# Load the plant dependency before the nested archive adapters.
from . import embodiment_connector_loaded_commission
from . import embodiment_annular_opposite_ik as ik

w = ik.w
SOURCE = ("embodiment-annular-opposite-ik-v1.json",
          "697dfd4dde2a4040f68db966c74bc29dae89557363e2603828941e6aeb500c20")
CALIBRATION = ("annular-fine-low_preload-0.304.json",
               "85c7d5b9f33162b433fd6a3868ab4a59becf25056cdc4f180f4e8157b6d06a04")


def admit(reg, audit, old_plan, state):
    first = audit["rows"][0]
    if (w.io.digest(reg) != ik.SEAL or audit["registration_sha256"] != ik.SEAL
            or reg["sweep_rad"] != -old_plan["sweep_rad"] or reg["phase_ticks"][0][0] != 16
            or w.io.digest(state) != reg["release_sha256"] or first["seed_q_rad"] != state["reference_q_rad"]
            or first["connection_start_q_rad"] != state["q_rad"] or first["goal_m"] != reg["xyz_boundaries_m"][1]
            or first["status"] != "static_pass" or not first["samples"] or first["ik"]["position_status"] != "reached"
            or not all(s["stock_pass"] and s["joint_limits"] for s in first["samples"])):
        raise ValueError("Unqualified first knot or changed release")
    goal = w.arc.circle_point(reg["center_m"],reg["radius_m"],reg["start_rad"]+reg["sweep_rad"]/4)
    if math.dist(goal,first["goal_m"]) > 1e-12:
        raise ValueError("Goal disagrees with signed sweep")
    return first["ik"]["retarget_q_rad"], first["goal_m"]


def report(root=w.io.ROOT):
    arc_ref = w.route.prior.previous.returning.ARC
    refs = (SOURCE,ik.SOURCE,arc_ref,CALIBRATION)
    static, registration, ring, sensed = [w.io.read(root,*ref) for ref in refs]
    plan = registration["registration"]
    state = ring["cases"]["145.462_mm"]["start"]
    target, goal = admit(plan,static,ring["plan"],state)
    if (static["sources"][ik.SOURCE[0]] != ik.SOURCE[1] or static["design"] != plan["design"]
            or sensed["start_sha256"] != plan["release_sha256"] or sensed["factors"] != plan["builds"]["low_preload"]
            or sensed["build"] != "low_preload" or sensed["estimate_nm"] != "0.304"
            or sensed["sources"][arc_ref[0]] != arc_ref[1]):
        raise ValueError("Sensor or plant lineage mismatch")
    arms = w.arc.arms
    enc = arms.loaded.enc
    src,dowel = enc.cam.seq.prior.replay.source,enc.cam.seq.prior.static.dowel
    nominal,prep = map(arms.io.pinned,(arms.loaded.source.AK70,src.parent.PREP))
    geo,bc = dowel.sim.source.transfer.wall,dowel.sim.source.radial.bc
    arm = geo.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),nominal["plan"]["section_mm"])
    design = plan["design"]
    if geo.properties(arm)["design_sha256"] != design["arm_sha256"] or prep["limits"] != plan["limits"]:
        raise ValueError("Changed arm or control limits")
    stock = dowel.sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    spring = w.route.prior.previous.Spring(*plan["nominal_spring"], *sensed["factors"])
    hook = SimpleNamespace(nominal=lambda q: .304 - spring.stiffness*q, actual=spring.actual)
    run = enc.route.drain.loaded.timed.prior.mass_plant.movement(arm,arm,stock,state,target,goal,16,
        design["inertia_kg_m2"],prep,mass=plan["payload_kg"],shoulder_spring=hook)
    checks,end = w.arc.advance(run,state,target,plan["caps"],design["mass_kg"])
    path = w.arc.measured(arm,[run],plan["center_m"],plan["radius_m"],plan["start_rad"],plan["sweep_rad"])
    rms = w.repeat.rms([run])
    checks.update(sampled_arc=path["max_arc_distance_m"] <= plan["arc_cap_m"],
                  shoulder_rms=rms[1] <= plan["shoulder_rms_cap_nm"])
    passed = all(checks.values())
    actual = w.repeat.returning.accounting.state(run["trace"][-1])
    return dict(schema="daedalus.annular-opposite-first.v1", sources=dict((*refs,arms.loaded.source.AK70,src.parent.PREP)),
                registration_sha256=ik.SEAL, start=state, start_sha256=plan["release_sha256"], target_q_rad=target,
                goal_m=goal, sweep_rad=plan["sweep_rad"], design=design, sensor_estimate_nm=.304,
                build_factors=sensed["factors"], nominal_spring=plan["nominal_spring"], limits=plan["limits"],
                caps=plan["caps"], payload_kg=plan["payload_kg"], arc_cap_m=plan["arc_cap_m"],
                shoulder_rms_cap_nm=plan["shoulder_rms_cap_nm"], run=run, sampled_path=path,
                phase_rms_nm=rms, checks=checks, passed=passed, achieved_terminal=actual,
                eligible_handoff=end if passed else None, six_second_rms_nm=None,
                scope="One 16-command closed-loop simulated index segment from the archived station state. "
                      "Arc deviations are measured at controller states against the registered finite arc. "
                      "Later knots, return, and full-route sensor choice remain unassessed.")


if __name__ == "__main__":
    print(json.dumps(report(),indent=2,sort_keys=True,allow_nan=False))
