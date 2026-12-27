"""One 150 g no-impulse load-step trial from the achieved 125 g label-roll release."""
import json
import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_connector_loaded_commission
from . import embodiment_spacer_disjoint_payload as mass_plant
from . import embodiment_frame_label_roll_retime as prior

SOURCE=("embodiment-frame-label-roll-retime-v1.json","abcc4c20dc335bbe5b759fab4acd8d91ad011489bd7cf68d7feb65d60c0a1567")
MASS=.150
io,seq=prior.io,prior.seq


def initial_request(arm,state,inertia,mass):
    q,v,ref=(np.asarray(state[k]) for k in ("q_rad","qd_rad_s","reference_q_rad"))
    shoulder,=(i for i,j in enumerate(arm.actuated_joints()) if j.name=="j2_shoulder")
    accel=36*(ref-q)-12*v
    rigid=mass_plant.loaded.payload.torque(arm,q,v,accel,mass)
    return mass_plant.payload.controller.compensate(rigid,accel,shoulder,inertia).tolist()


def report():
    src=seq.prior.replay.source
    refs=(SOURCE,prior.SOURCE,prior.replay.SOURCE,seq.prior.static.FIXTURE,src.NOMINAL,src.parent.PREP)
    control,failed,static,fixture,donor,prep=map(io.pinned,refs)
    reg=control["registration"]
    state=seq.prior.replay.check_release(fixture,donor)
    selected=prior.replay.target_for_shared_action(static)
    if (io.digest(reg)!=control["registration_sha256"] or io.digest(state)!=reg["start_sha256"] or
            reg["payload_kg"]!=.125 or reg["caps"]!=donor["caps"] or reg["limits"]!=prep["limits"] or
            reg["design"]!=donor["identity"] or reg["rates_hz"]!=[32,256] or
            reg["model"]!=static["model"]["sha256"] or list(selected)!=reg["action_and_joint_target"] or
            any(reg["sources"].get(n)!=h for n,h in refs[1:]) or
            prior.assess(control["run"],failed,state,48)!=control["candidate"] or not control["candidate"]["passed"]):
        raise ValueError("Changed 48-tick control or design")
    dowel=seq.prior.static.dowel
    geo,bc=dowel.sim.source.transfer.wall,dowel.sim.source.radial.bc
    arm=geo.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),tuple(donor["section_mm"]))
    props=geo.properties(arm)
    if props!=donor["properties"]:
        raise ValueError("Changed arm")
    plan=dict(sources=dict(refs),control_trace=control["candidate"]["trace"],fixed_cartesian_command=selected[0],
              goal_m=reg["goal_m"],fixed_joint_target=selected[1],model=reg["model"],start_sha256=io.digest(state),
              known_tcp_payload_kg=MASS,commissioned_payload_kg=.125,design=reg["design"],ticks=48,
              rates_hz=reg["rates_hz"],limits=reg["limits"],caps=reg["caps"],new_rollouts_max=1)
    seal=io.digest(plan)
    stock=dowel.sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    loaded=dict(donor,payload_kg=MASS)
    start_ep=dowel.endpoint(arm,props,stock,state["q_rad"],forward_kinematics(arm,state["q_rad"]).tool_position(),
                            donor["identity"]["mass_kg"],loaded)
    target_ep=dowel.endpoint(arm,props,stock,selected[1],reg["goal_m"],donor["identity"]["mass_kg"],loaded)
    inertia=donor["identity"]["inertia_kg_m2"]
    requests={str(m):initial_request(arm,state,inertia,m) for m in (.125,MASS)}
    if not np.allclose(requests["0.125"],control["run"]["trace"][0]["command"]["requested_nm"],atol=1e-12,rtol=0):
        raise ValueError("Nominal initial controller mismatch")
    result=dict(schema="daedalus.frame_label_roll_payload.v1",plan=plan,plan_sha256=seal,
                baseline=control["candidate"],start_static=start_ep,target_static=target_ep,initial_requested_nm=requests,
                run=None,checks=None,status="withheld_static",qualified_end=None,
                scope="Matched 125 g achieved q, qdot and reference; ideal instantaneous point-load change without impulse. "
                      "Actuator feedback gains fixed; controller feedforward, rigid plant and beam know the changed mass. "
                      "No independently commissioned 150 g release or hardware verification.")
    if not (start_ep["eligible"] and target_ep["eligible"]):
        return result
    run=mass_plant.movement(arm,arm,stock,state,selected[1],reg["goal_m"],48,inertia,prep,mass=MASS)
    trace=run["trace"]
    if (io.digest(trace)!=run["trace_sha256"] or any(trace[0][k]!=v for k,v in state.items()) or
            not np.allclose(requests[str(MASS)],trace[0]["command"]["requested_nm"],atol=1e-12,rtol=0) or
            any(any(r["command"]["gravity_correction_nm"]) for r in trace if r["command"]) or
            (run["checks"]["completed"] and run["source_reference_sha256"]!=control["run"]["source_reference_sha256"])):
        raise ValueError("Wrong mass, bias, reference or release")
    checks={k:v for k,v in run["checks"].items() if k not in ("terminal_joint","terminal_speed")}
    checks.update(mass=target_ep["checks"]["mass"],torque_budget=run["peak_requested_nm"]<=reg["caps"]["requested_torque_nm"],
                  stress_budget=run["stress_pa"]<=reg["caps"]["stress_pa"])
    if set(checks)!=set(result["baseline"]["checks"]):
        raise ValueError("Changed physical gates")
    passed=all(checks.values())
    result.update(run=run,checks=checks,status="passed" if passed else "failed",
                  qualified_end={k:trace[-1][k] for k in state} if passed else None)
    return result


if __name__=="__main__":
    print(json.dumps(report(),indent=2,sort_keys=True,allow_nan=False))
