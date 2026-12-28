"""Direct station return from the verified opposite-sector outward index."""
import json
import math
from types import SimpleNamespace

from . import embodiment_connector_loaded_commission
from . import embodiment_annular_opposite_index as outward

w = outward.w
SOURCE = ("embodiment-annular-opposite-index-v1.json",
          "462fcb133f9b08eeadc8e421548fccbff2c504664130a6a37669fdfe6fed0653")


def prefix(index, first):
    if not index["passed"]:
        return None, []
    state = outward.qualified(first)
    runs = [first["run"]]
    if state is None or index["first_trace_sha256"] != runs[0]["trace_sha256"] or len(index["suffix"]) != 3:
        raise ValueError("Incomplete predecessor")
    for number,row in enumerate(index["suffix"],2):
        if (row["knot"] != number or row["start"] != state or row["status"] != "passed"
                or row["predecessor_trace_sha256"] != runs[-1]["trace_sha256"]):
            raise ValueError("Broken predecessor lineage")
        run = row["run"]
        checks,state = w.arc.advance(run,state,row["target_q_rad"],index["caps"],index["design"]["mass_kg"])
        checks.update(sampled_arc=row["sampled_path"]["max_arc_distance_m"] <= index["arc_cap_m"],
                      shoulder_rms=w.repeat.rms([run])[1] <= index["shoulder_rms_cap_nm"])
        if state is None or checks != row["checks"] or not all(checks.values()):
            raise ValueError("Unqualified outward knot")
        runs.append(run)
    rms = w.repeat.rms(runs)
    if (index["observed_ticks"]!=64 or index["eligible_handoff"]!=state or index["achieved_terminal"]!=state
            or rms!=index["full_index_rms_nm"] or rms[1]>index["shoulder_rms_cap_nm"]):
        raise ValueError("Incorrect outward duty or terminal state")
    return state,runs


def report(root=w.io.ROOT):
    ref = w.repeat.returning.accounting.RETURN
    refs = (SOURCE,outward.SOURCE,outward.first.ik.SOURCE,ref)
    index,first,reg,control = [w.io.read(root,*pin) for pin in refs]
    plan = reg["registration"]
    station = control["cases"]["145.462_mm"]
    if (index["sources"][outward.SOURCE[0]] != outward.SOURCE[1] or w.io.digest(plan) != index["registration_sha256"]
            or index["build_factors"] != [0.95,1.05] or index["sensor_estimate_nm"] != .304
            or station["design"] != index["design"] or station["station_release"] != first["start"]
            or station["target_q_rad"] != first["start"]["reference_q_rad"] or control["ticks"] != plan["phase_ticks"][1][0]
            or control["payload_kg"] != plan["payload_kg"] or control["limits"] != plan["limits"]
            or math.dist(control["goal_m"],plan["xyz_boundaries_m"][0])>1e-12):
        raise ValueError("Changed return protocol")
    start,runs = prefix(index,first)
    record = dict(schema="daedalus.annular-opposite-return.v1",sources=dict(refs),design=index["design"],
                  registration_sha256=index["registration_sha256"],station_release_sha256=plan["release_sha256"],
                  build_factors=index["build_factors"],sensor_estimate_nm=index["sensor_estimate_nm"],
                  nominal_spring=plan["nominal_spring"],ticks=control["ticks"],goal_m=control["goal_m"],
                  target_q_rad=station["target_q_rad"],caps=plan["caps"],limits=plan["limits"],payload_kg=plan["payload_kg"],
                  shoulder_rms_cap_nm=plan["shoulder_rms_cap_nm"],six_second_rms_nm=None,
                  scope="One direct point-to-point return. Achieved terminal state is conditional on this "
                        "simulated build and reading. Four-second duty excludes setup. No second index assessed.")
    if start is None:
        return dict(record,status="blocked_index",run=None,eligible_handoff=None)
    arms = w.arc.arms
    enc = arms.loaded.enc
    src,dowel = enc.cam.seq.prior.replay.source,enc.cam.seq.prior.static.dowel
    nominal,prep = map(arms.io.pinned,(arms.loaded.source.AK70,src.parent.PREP))
    record["sources"].update((arms.loaded.source.AK70,src.parent.PREP))
    geo,bc = dowel.sim.source.transfer.wall,dowel.sim.source.radial.bc
    arm = geo.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),nominal["plan"]["section_mm"])
    if geo.properties(arm)["design_sha256"]!=index["design"]["arm_sha256"] or prep["limits"]!=plan["limits"]:
        raise ValueError("Changed physical arm or limits")
    stock=dowel.sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    spring=w.route.prior.previous.Spring(*plan["nominal_spring"],*index["build_factors"])
    hook=SimpleNamespace(nominal=lambda q:.304-spring.stiffness*q,actual=spring.actual)
    run=enc.route.drain.loaded.timed.prior.mass_plant.movement(arm,arm,stock,start,station["target_q_rad"],
        control["goal_m"],control["ticks"],index["design"]["inertia_kg_m2"],prep,mass=plan["payload_kg"],shoulder_spring=hook)
    enc.comparison.verify_trace(run,start)
    checks={k:v for k,v in run["checks"].items() if k not in ("terminal_joint","terminal_speed")}
    caps=plan["caps"]
    checks.update(mass=index["design"]["mass_kg"]<=caps["mass_kg"],torque_budget=run["peak_requested_nm"]<=caps["requested_torque_nm"],
                  stress_budget=run["stress_pa"]<=caps["stress_pa"])
    actual=w.repeat.returning.accounting.state(run["trace"][-1])
    if (set(checks)!=arms.loaded.choice.panel.GATES or (checks["completed"] and
            (run["trace"][-1]["tick"]!=64 or math.dist(actual["reference_q_rad"],station["target_q_rad"])>1e-12))):
        raise ValueError("Wrong gates or command endpoint")
    phase=w.repeat.rms([run])
    cumulative=w.repeat.rms(runs+[run])
    checks.update(return_shoulder_rms=phase[1]<=plan["shoulder_rms_cap_nm"],
                  cumulative_shoulder_rms=cumulative[1]<=plan["shoulder_rms_cap_nm"])
    passed=all(checks.values())
    return dict(record,start=start,predecessor_trace_sha256=runs[-1]["trace_sha256"],run=run,checks=checks,
                achieved_terminal=actual,eligible_handoff=actual if passed else None,
                observed_return_rms_nm=phase,observed_cumulative_rms_nm=cumulative,
                four_second_rms_nm=cumulative if checks["completed"] else None,
                reproduced_initial_station_state=(actual==first["start"]),status="passed" if passed else "failed")


if __name__=="__main__":
    print(json.dumps(report(),indent=2,sort_keys=True,allow_nan=False))
