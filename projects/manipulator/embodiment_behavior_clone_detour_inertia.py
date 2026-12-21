"""Compare gravity and effective root loads on archived 192 Hz detour motion."""
import json

import numpy as np
from . import embodiment_behavior_clone_detour_acceleration as replay
from . import embodiment_fixture_distributed as distributed
from .embodiment_fixture_wrench import wrench

SOURCE = ("embodiment-behavior-clone-detour-acceleration-v1.json",
          "b23933bffbda2b675e02cc7fa7963611a96ec6bccd1afc80b862bfc99c3f643f")
fb = replay.fb


def evaluate(arm,q,v,a,mass):
    load = wrench(arm,q,v,a,mass,[0.,0.,0.])
    integrated = distributed.loads(arm,q,v,a,mass,[0.,0.,0.])
    ef = float(np.max(abs(np.subtract(integrated["total_root_force_n"],load["effective_force_n"]))))
    em = float(np.max(abs(np.subtract(integrated["total_root_moment_nm"],load["effective_moment_nm"]))))
    if not np.isfinite([ef,em]).all() or max(ef,em)>1e-10:
        raise ValueError("Distributed and rigid free-body loads disagree")
    gravity = float(np.linalg.norm(load["gravity_moment_nm"][1:]))
    return dict(**load,gravity_bending_nm=gravity,bending_change_nm=load["bending_nm"]-gravity,
                force_balance_error_n=ef,moment_balance_error_nm=em)


def study():
    data = fb.dynamics.load(*SOURCE)
    if data["payload_kg"]!=.25 or data["plant_hz"]!=192:
        raise ValueError("Changed payload or sampling")
    original = replay.structural.beam.split.model.source.matched.inputs()[-2]
    cases = {}
    for wall in (2,3):
        name = f"{wall}mm"
        arm = replay.structural.beam.section_arm(original,(50,70,wall))
        case = data["cases"][name]
        if fb.bc._digest(arm.model_dump(mode="json"))!=case["plant_sha256"]:
            raise ValueError("Changed arm")
        elbow = next(i for i,j in enumerate(arm.actuated_joints()) if j.child=="forearm")
        cases[name] = {}
        for key,leg in case["legs"].items():
            rows = []
            samples = leg["samples"]
            if len(samples)!=100 or fb.bc._digest(samples)!=leg["trace_sha256"]:
                raise ValueError("Changed motion trace")
            for i,s in enumerate(samples):
                q,v,a = (np.array(s[k]) for k in ("q_rad","v_rad_s","a_rad_s2"))
                row = evaluate(arm,q,v,a,data["payload_kg"])
                applied = leg["applied_commands_nm"][s["command_tick"]][elbow]
                diff = abs(applied-row["projected_elbow_output_nm"])
                if not np.isfinite(diff) or diff>1e-8:
                    raise ValueError("Independent elbow command mismatch")
                rows.append(dict(substep=i,elbow_torque_error_nm=diff,**row))
            cases[name][key] = dict(trace_sha256=leg["trace_sha256"],plant_sha256=case["plant_sha256"],samples=rows,
                peaks={k:max(rows,key=lambda r:r[k])["substep"] for k in
                       ("gravity_bending_nm","bending_nm","inertial_bending_nm","elbow_torque_error_nm",
                        "force_balance_error_n","moment_balance_error_nm")})
    return fb.bc.seal(dict(schema="daedalus.bc_detour_inertia.v1",source_sha256=SOURCE[1],payload_kg=.25,
        payload_com_tool_m=[0,0,0],plant_hz=192,cases=cases,
        scope="Forearm-root axes, local Y/Z bending. Gravity plus translational and rotary inertial loads "
              "of the forearm, distal links and TCP point mass at the sampled substep starts. "
              "Rigid-body model with clamped-section kinematics. No flexible dynamics or inferred stress or deflection."))


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
