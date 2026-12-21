"""Reconstruct plant substeps under archived applied torques on the wrist detour."""
import json

import numpy as np
from core.assembly import position_jacobian
from . import embodiment_behavior_clone_detour_structure as structural

fb = structural.fb
access = structural.destination.hold.access
SOURCES = {k:structural.SOURCES[k] for k in ("outbound","inbound")}


def replay(plant, leg, wall):
    row = leg["cases"][wall]
    torques = row["applied_commands_nm"]
    positions = row["motion"]["control_tick_q_rad"]
    if (row["status"] != "complete" or len(torques) != 25 or len(positions) != 26 or
            (leg["plant_hz"],leg["controller_hz"],leg["payload_kg"]) != (192,48,.25)):
        raise ValueError("Incomplete or incompatible leg")
    delta = access.loaded.model.yaw_delta(plant.link("base_column"),access.loaded.model.source.DENSITY)
    q,v = (np.array(row["initial_state"][k]) for k in ("q_rad","v_rad_s"))
    samples = []
    errors = []
    speeds = []
    for tick,expected in enumerate(positions):
        errors.append(float(np.max(abs(q-expected))))
        speeds.append(abs(float(np.linalg.norm(position_jacobian(plant,q)@v))-row["motion"]["trace"][tick]["speed_m_s"]))
        if tick == len(torques):
            break
        torque = np.array(torques[tick])
        for sub in range(4):
            def observe(arm,pos,vel,applied,density):
                a = access.loaded.payload.acceleration(arm,pos,vel,applied,density,delta=delta,payload_kg=.25)
                if len(samples)==4*tick+sub:
                    samples.append(dict(substep=4*tick+sub,command_tick=tick,q_rad=pos.tolist(),
                                        v_rad_s=vel.tolist(),a_rad_s2=a.tolist()))
                return a
            q,v = fb.midpoint_step(plant,q,v,torque,1/192,plant_acceleration=observe)
    final_velocity_error = float(max(abs(v-row["arrival"]["v_rad_s"])))
    if not np.isfinite(errors+speeds+[final_velocity_error]).all() or max(errors+speeds+[final_velocity_error])>1e-12:
        raise ValueError("Integrated trajectory differs from archived boundary")
    peak = max(samples,key=lambda s:max(abs(np.asarray(s["a_rad_s2"]))))
    j = int(np.argmax(np.abs(peak["a_rad_s2"])))
    return dict(samples=samples,trace_sha256=fb.bc._digest(samples),torque_sha256=fb.bc._digest(torques),
                applied_commands_nm=torques,verified_control_boundaries=len(errors),max_position_error_rad=max(errors),
                max_tcp_speed_error_m_s=max(speeds),final_velocity_error_rad_s=final_velocity_error,
                final_state=dict(q_rad=q.tolist(),v_rad_s=v.tolist()),peak_joint_acceleration=dict(
                    substep=peak["substep"],joint=plant.actuated_joints()[j].name,signed_rad_s2=peak["a_rad_s2"][j]))


def study():
    data={k:fb.dynamics.load(*s) for k,s in SOURCES.items()}
    identities=fb.dynamics.load(*structural.destination.hold.SOURCE)
    original=structural.beam.split.model.source.matched.inputs()[-2]
    cases={}
    for wall in (2,3):
        name=f"{wall}mm"
        arm=structural.beam.section_arm(original,(50,70,wall))
        digest=fb.bc._digest(arm.model_dump(mode="json"))
        if digest!=identities["cases"][name]["plant_sha256"]:
            raise ValueError("Plant identity changed")
        cases[name]=dict(plant_sha256=digest,legs={k:replay(arm,a,name) for k,a in data.items()})
    return fb.bc.seal(dict(schema="daedalus.bc_detour_acceleration.v1",source_sha256={k:s[1] for k,s in SOURCES.items()},
                           controller_hz=48,plant_hz=192,payload_kg=.25,cases=cases,
                           scope="Acceleration at each left substep boundary under the current held torque, before "
                                 "explicit midpoint integration. Final state has no successor torque. Hold intervals "
                                 "and structural loads are outside this record."))


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
