"""Shared pose perturbation witness for the three-pose wall screen."""
import json

import numpy as np

from core.assembly import forward_kinematics, gravity_vector, joint_torques, position_jacobian
from . import embodiment_behavior_clone_load_triples as triples

PAIR = triples.pair
SOURCE = ("embodiment-behavior-clone-load-triples-v1.json",
          "a42a977c51a3b9801c840d59a8a1a47849b52387beacc352c0e8e9ba56075b84")


def study():
    load = PAIR.envelope.fb.dynamics.load
    archive = load(*SOURCE)
    poses = load(*PAIR.SOURCES["poses"])["poses"]
    winner = next(c for c in archive["cases"] if c["ticks"][-1] == archive["best_tick"])
    return perturb(archive, winner, poses, SOURCE[1])


def perturb(archive, winner, poses, source_sha):
    q0 = np.array([poses[str(t)]["q_rad"] for t in winner["ticks"]])
    access = PAIR.envelope.access
    original = access.loaded.model.source.matched.inputs()[-2]
    arms = [access.tare.beam.section_arm(original,(50,70,w)) for w in (2,3)]
    joints = original.actuated_joints()
    low = np.array([j.lower_limit for j in joints])
    high = np.array([j.upper_limit for j in joints])
    channels = archive["channels"]
    ix = [next(i for i,j in enumerate(joints) if j.name == n) for n in channels]
    if np.any((q0 < low) | (q0 > high)):
        raise ValueError("Nominal pose outside travel")
    gravity = gravity_vector()
    def torques(q):
        coeff, diff, dynamics = [], [], []
        for pose in q:
            fk = forward_kinematics(original,pose)
            tare = [joint_torques(a,pose,access.loaded.model.source.DENSITY)[ix] for a in arms]
            tcp = fk.tool_position()
            jac = position_jacobian(original,pose,point_world=tcp)
            row = [-(jac.T @ gravity)[ix]]
            for axis in fk.tool[:3,:3].T:
                shifted = position_jacobian(original,pose,point_world=tcp+axis)
                row.append(-((shifted-jac).T @ gravity)[ix])
            coeff.append(np.column_stack(row))
            diff.append(tare[0]-tare[1])
            dynamics.append((fk,tare))
        return np.vstack(coeff),np.concatenate(diff),dynamics
    def evaluate(q):
        coeff,diff,dynamics = torques(q)
        params,bound = PAIR.minimize_gap(diff,coeff,archive["mass_limits_kg"],archive["center_half_width_m"])
        return params,bound,dynamics
    params,nominal,_ = evaluate(q0)
    if abs(nominal["upper_nm"]-winner["direct_witness_gap_nm"])>1e-10:
        raise ValueError("Nominal three-pose separation changed")
    weights = np.array(nominal["projection_weights"])
    # Use local sensitivities only to choose a search direction. Every reported
    # counterexample is recomputed using nonlinear FK and physical torques.
    def projected(q):
        coeff,diff,_=torques(q)
        return weights @ (diff+coeff@(params[0]-params[1]))
    direction = np.zeros_like(q0)
    for i,j in np.ndindex(q0.shape):
        step = np.zeros_like(q0)
        step[i,j] = 1e-6
        plus = np.clip(q0+step, low, high)
        minus = np.clip(q0-step, low, high)
        change = projected(plus) - projected(minus)
        direction[i,j] = -np.sign(change) if abs(change)>1e-15 else 0
    threshold = archive["overlap_threshold_nm"]
    trials = []
    for degrees in (.01,.025,.05,.1,.25,.5,1.,2.,5.):
        q = np.clip(q0 + np.deg2rad(degrees)*direction,low,high)
        params,bound,dynamics = evaluate(q)
        trials.append(dict(bound_deg=degrees,minimax_upper_nm=bound["upper_nm"]))
        if bound["upper_nm"] < threshold:
            break
    else:
        raise ValueError("No witness found on bounded search direction")
    models=[]
    for wall,p in enumerate(params):
        m = p[0]
        center = p[1:]/m
        if not .2-1e-12 <= m <= .3+1e-12 or max(abs(center)) > .1+1e-12:
            raise ValueError("Load outside declared envelope")
        # Project solver roundoff back inside the physical envelope before direct replay.
        m = float(np.clip(m,*archive["mass_limits_kg"]))
        center = np.clip(center,-archive["center_half_width_m"],archive["center_half_width_m"])
        readings=[]
        for fk,tare in dynamics:
            point = fk.tool_position()+fk.tool[:3,:3]@center
            readings.extend(tare[wall]-[fk.joint_axes[n]@np.cross(point-fk.joint_origins[n],m*gravity)
                                        for n in channels])
        models.append(dict(wall_mm=wall+2,mass_kg=m,center_tool_m=center.tolist(),ideal_nm=readings))
    raw=(np.array(models[0]["ideal_nm"])+models[1]["ideal_nm"])/2
    for w in models:
        error = raw - w["ideal_nm"]
        if max(abs(error)) > threshold/2:
            raise ValueError("Nonlinear witness replay failed")
        w["required_error_nm"]=error.tolist()
    return PAIR.envelope.fb.bc.seal(dict(schema="daedalus.bc_pose_uncertainty.v1",
        source_sha256=source_sha,pose_source_sha256=PAIR.SOURCES["poses"][1],ticks=winner["ticks"],
        channels=channels,nominal_gap_nm=nominal["upper_nm"],overlap_threshold_nm=threshold,
        trials=trials,ambiguity_witness_bound_deg=degrees,nominal_q_rad=q0.tolist(),actual_q_rad=q.tolist(),
        perturbation_deg=np.rad2deg(q-q0).tolist(),joint_limits_rad=np.column_stack((low,high)).tolist(),
        models=models,common_offset_corrected_readings_nm=raw.tolist(),
        scope="Both wall hypotheses share exactly the same true pose at each reading. Errors may vary by joint "
              "and pose. Each hypothesis has a fixed point payload across all poses. A single clipped search "
              "direction gives an upper bound on the perturbation needed for ambiguity. Smaller tested "
              "radii are directional controls only. No global robustness threshold or acquisition test."))


if __name__ == "__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
