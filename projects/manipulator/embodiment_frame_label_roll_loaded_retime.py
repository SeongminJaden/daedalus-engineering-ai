"""One 64-tick 150 g label-roll trial compared with the failed loaded 48-tick movement."""
import json
from . import embodiment_connector_loaded_commission
from . import embodiment_frame_label_roll_payload as prior

SOURCE=("embodiment-frame-label-roll-payload-v1.json","861c30bcb905b20cad0cb602df77655fb9fc28e4dd8b5f302fda3ab5b8afff4e")
ROSTER=(48,64)
io,seq=prior.io,prior.seq


def assess(run,control,state,ticks):
    p=control["plan"]
    trace=run["trace"]
    if (ticks not in ROSTER or run["ticks"]!=ticks or io.digest(trace)!=run["trace_sha256"]
            or any(trace[0][k]!=v for k,v in state.items())
            or trace[0]["command"]!=control["run"]["trace"][0]["command"]
            or (run["checks"]["completed"] and len(trace)!=ticks+1)):
        raise ValueError("Different state, controller, clock or trace")
    knots=[state["reference_q_rad"],p["fixed_joint_target"]]
    for i,row in enumerate(trace):
        ref,_,_=prior.mass_plant.loaded.reference(knots,[ticks],i)
        if (row["tick"]!=i or row["time_s"]!=i/32 or row["reference_q_rad"]!=ref.tolist() or
                (row["command"] is not None and any(row["command"]["gravity_correction_nm"]))):
            raise ValueError("Changed reference schedule or controller bias")
    checks={k:v for k,v in run["checks"].items() if k not in ("terminal_joint","terminal_speed")}
    checks.update(mass=p["design"]["mass_kg"]<=p["caps"]["mass_kg"],torque_budget=run["peak_requested_nm"]<=p["caps"]["requested_torque_nm"],
                  stress_budget=run["stress_pa"]<=p["caps"]["stress_pa"])
    if set(checks)!=set(control["checks"]):
        raise ValueError("Different physical gates")
    return dict(checks=checks,passed=all(checks.values()),ticks=ticks,trace_sha256=run["trace_sha256"],
                error_at_48_ticks_m=next((r["error_m"] for r in trace if r["tick"]==48),None),
                final_error_m=trace[-1]["error_m"] if checks["completed"] else None,
                **{k:run[k] for k in ("peak_requested_nm","stress_pa","min_gap_mm","displacement_m","clipped_commands")})


def report():
    src=seq.prior.replay.source
    refs=(SOURCE,seq.prior.static.FIXTURE,src.NOMINAL,src.parent.PREP)
    control,fixture,donor,prep=map(io.pinned,refs)
    p=control["plan"]
    state=seq.prior.replay.check_release(fixture,donor)
    if (io.digest(p)!=control["plan_sha256"] or any(p["sources"].get(n)!=h for n,h in refs[1:])
            or io.digest(state)!=p["start_sha256"] or donor["identity"]!=p["design"] or p["limits"]!=prep["limits"]
            or p["caps"]!=donor["caps"] or p["known_tcp_payload_kg"]!=.150 or p["commissioned_payload_kg"]!=.125
            or p["rates_hz"]!=[32,256] or not all(control[k]["eligible"] for k in ("start_static","target_static"))):
        raise ValueError("Unmatched control, release or loaded endpoints")
    baseline=assess(control["run"],control,state,48)
    if baseline["checks"]!=control["checks"] or baseline["passed"] or control["status"]!="failed":
        raise ValueError("Changed loaded baseline")
    reg=dict(parent_plan_sha256=control["plan_sha256"],sources=dict(refs),roster=ROSTER,new_rollouts=1,
             command_m=p["fixed_cartesian_command"],goal_m=p["goal_m"],target_q_rad=p["fixed_joint_target"],
             model=p["model"],start_sha256=p["start_sha256"],payload_kg=.150,commissioned_payload_kg=.125,
             caps=p["caps"],limits=p["limits"],design=p["design"],rates_hz=p["rates_hz"])
    seal=io.digest(reg)
    dowel=seq.prior.static.dowel
    geo,bc=dowel.sim.source.transfer.wall,dowel.sim.source.radial.bc
    arm=geo.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),tuple(donor["section_mm"]))
    if geo.properties(arm)!=donor["properties"]:
        raise ValueError("Different plant")
    stock=dowel.sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    run=prior.mass_plant.movement(arm,arm,stock,state,p["fixed_joint_target"],p["goal_m"],64,p["design"]["inertia_kg_m2"],
                                  prep,mass=reg["payload_kg"])
    candidate=assess(run,control,state,64)
    return dict(schema="daedalus.frame_label_roll_loaded_retime.v1",registration=reg,registration_sha256=seal,
                baseline=baseline,candidate=candidate,run=run,
                qualified_end={k:run["trace"][-1][k] for k in state} if candidate["passed"] else None,
                scope="One exploratory 2.0 s deadline versus the earlier 1.5 s deadline. The known 150 g plant, "
                      "feedforward and beam use the same prescribed load step from the 125 g achieved release. "
                      "Independent heavy-load commissioning and hardware are unassessed.")


if __name__=="__main__":
    print(json.dumps(report(),sort_keys=True,indent=2,allow_nan=False))
