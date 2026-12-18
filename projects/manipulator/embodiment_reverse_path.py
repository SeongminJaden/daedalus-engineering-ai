"""Qualify a time-reversed version of the existing two-second transfer before closed-loop replay."""
import json
import numpy as np
from scipy.spatial.transform import Rotation

from core.assembly import forward_kinematics
from .embodiment_path import screen
from .embodiment_path_replay import (COM, PATH_SHA256, TARGETS, inverse_dynamics, point_terms,
                                    qualified_designs, segment_samples, waypoints)

SUBDIVISIONS = 8


def reverse_waypoints(design):
    return [dict(index=i,original_index=r["index"],q_rad=r["q_rad"],solved=r["solved"])
            for i,r in enumerate(reversed(design["waypoints"]))]


def cartesian_reference(steps):
    return waypoints(TARGETS[1],TARGETS[0],steps)


def analyze(role,choice,arm,design):
    knots = reverse_waypoints(design)
    kinematics = screen(arm,knots,2.,speed_limit=2.,accel_limit=8.)
    result = dict(role=role,design_sha256=choice["design_sha256"],waypoints=knots,kinematic_screen=kinematics)
    if kinematics["failed_waypoints"]:
        return dict(**result,qualified=False,torque_screens=[])
    q = np.array([k["q_rad"] for k in knots])
    times = np.linspace(0.,2.,len(knots))
    ref = cartesian_reference((len(q)-1)*SUBDIVISIONS)
    sites = list(segment_samples(q,times,SUBDIVISIONS))
    torques = {m:[] for m in (.5,.55)}
    pos_errors, angle_errors, knot_errors = [],[],[]
    for i,j,position,v,a in sites:
        target = ref[i*SUBDIVISIONS+j]
        pose = forward_kinematics(arm,position).tool
        pos = np.linalg.norm(pose[:3,3]-target["position_base_m"])
        angle = Rotation.from_matrix(np.asarray(target["rotation_base"]) @ pose[:3,:3].T).magnitude()
        pos_errors.append(pos)
        angle_errors.append(angle)
        if j in (0,SUBDIVISIONS):
            knot_errors.append([pos,angle])
        empty = inverse_dynamics(arm,position,v,a,2700.)
        unit_m,unit_g,unit_c = point_terms(arm,position,v,1.,COM)
        for mass,observations in torques.items():
            observations.append(empty+mass*(unit_m@a+unit_g+unit_c))
    screens = []
    for mass,values in torques.items():
        magnitudes = np.abs(values)
        peaks = magnitudes.max(axis=0)
        site,axis = np.unravel_index(magnitudes.argmax(),magnitudes.shape)
        i,j = sites[site][:2]
        screens.append(dict(payload_kg=mass,peak_abs_output_nm=peaks.tolist(),margins_nm=(10.-peaks).tolist(),
                            passes=bool(np.all(peaks<=10.)),limiting_joint=arm.actuated_joints()[axis].name,
                            signed_demand_nm=float(values[site][axis]),segment=i,time_s=2*ref[i*SUBDIVISIONS+j]["time_fraction"],
                            segment_fraction=j/SUBDIVISIONS))
    boundaries = [sites[0][3].tolist(),sites[-1][3].tolist()]
    margins = []
    for joint,row in zip(arm.actuated_joints(),kinematics["joints"]):
        gap = min(row["min_q_rad"]-joint.lower_limit,joint.upper_limit-row["max_q_rad"])
        margins.append(dict(joint=joint.name,margin_rad=float(gap)))
    knot_pos,knot_angle = np.max(knot_errors,axis=0)
    qualified = (kinematics["status"]=="pass" and all(s["passes"] for s in screens)
                 and np.max(np.abs(boundaries))<1e-12 and knot_pos<=1e-7 and knot_angle<=1e-7)
    return dict(**result,qualified=bool(qualified),endpoint_qd_rad_s=boundaries,travel_margins=margins,
                torque_screens=screens, torque_evaluations=len(sites),max_sampled_position_error_m=float(max(pos_errors)),
                max_sampled_orientation_error_rad=float(max(angle_errors)),max_knot_position_error_m=float(knot_pos),
                max_knot_orientation_error_rad=float(knot_angle))


def study():
    cases = [analyze(role,choice,arm,design) for role,choice,arm,design in qualified_designs()]
    return dict(schema="daedalus.reverse_path.v1",source_path_sha256=PATH_SHA256,path_id="offset_to_forward",
                duration_s=2., reference=cartesian_reference(12),samples_per_segment=SUBDIVISIONS+1,
                payload_center_tool_m=COM,nominal_payload_kg=.5,physical_payload_kg=.55,torque_limits_nm=[10.]*6,
                speed_limit_rad_s=2.,accel_limit_rad_s2=8.,cases=cases,
                scope="Related synthetic path obtained by reversing the frozen knots. Independent Cartesian reference uses "
                      "the exchanged endpoints and quintic progression. Joint limits cover the interpolating cubics. "
                      "Inverse dynamics and Cartesian errors are sampled, including both sides of interior knots. No forward replay.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
