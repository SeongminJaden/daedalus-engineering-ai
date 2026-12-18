"""Measure Cartesian interpolation and sampled payload torque on frozen development paths."""
import hashlib
import json

import numpy as np
from scipy.spatial.transform import Rotation

from core.assembly import forward_kinematics
from physics.dynamics.equations import inverse_dynamics
from .embodiment_fixture_ik import DEVELOPMENT_IDS, MANIFEST_SHA256, load_spec
from .embodiment_forward import frozen_arms, point_terms
from .embodiment_path import waypoints
from .embodiment_path_load import segment_samples
from .embodiment_tasks import ROOT

IK_SHA256 = "8ce1b1215032a9c7092cbd4f7faa488e85f07de80c87d35d0edd4fe8309968f3"


def load_paths(raw):
    if hashlib.sha256(raw).hexdigest() != IK_SHA256:
        raise ValueError("Frozen panel IK file digest mismatch")
    return json.loads(raw)


def measure(arm, design, reference, spec):
    result = dict(role=design["role"], design_sha256=design["design_sha256"],
                  kinematic_status=design["kinematics"]["status"])
    if result["kinematic_status"] != "pass":
        return dict(**result, status="unassessed", failed_waypoints=design["kinematics"]["failed_waypoints"])
    count = spec["qualification"]["sampled_load_subdivisions_per_segment"]
    duration = spec["reference"]["transfer_s"]
    center = np.asarray(spec["controller"]["known_payload_center_tool_m"])
    loads = [spec["controller"]["nominal_payload_kg"], spec["evaluator_only"]["physical_payload_kg"]]
    limits = np.array(spec["qualification"]["output_limits_nm"])
    q = np.array([row["q_rad"] for row in design["waypoints"]])
    rows = []
    torques = {mass: [] for mass in loads}
    for i, j, position, speed, accel in segment_samples(q, np.linspace(0., duration, len(q)), count):
        target = reference[i*count+j]
        transform = forward_kinematics(arm, position).tool
        rotation = np.array(target["rotation_base"])
        delta = transform[:3, 3] - target["position_base_m"]
        rows.append(dict(segment=i, subdivision=j, time_s=duration*target["time_fraction"],
                         side="right" if j == 0 else "left" if j == count else "interior",
                         position_error_m=float(np.linalg.norm(delta)),
                         orientation_error_rad=float(Rotation.from_matrix(rotation @ transform[:3, :3].T).magnitude()),
                         payload_center_error_m=float(np.linalg.norm(delta+(transform[:3,:3]-rotation)@center))))
        unloaded = inverse_dynamics(arm, position, speed, accel, 2700.)
        inertia, gravity, bias = point_terms(arm, position, speed, 1., center)
        for mass in loads:
            torques[mass].append(unloaded + mass*(inertia @ accel + gravity + bias))
    screens = []
    for mass, values in torques.items():
        witnesses = []
        for index, joint in enumerate(arm.actuated_joints()):
            site = int(np.argmax(np.abs(np.asarray(values)[:,index])))
            demand = float(values[site][index])
            witnesses.append(dict(joint=joint.name, signed_torque_nm=demand, margin_nm=float(limits[index]-abs(demand)),
                                  **{k:rows[site][k] for k in ("segment","subdivision","side","time_s")}))
        screens.append(dict(payload_kg=mass, passes=all(w["margin_nm"] >= 0 for w in witnesses),
                            joints=witnesses, limiting_joint=min(witnesses,key=lambda w:w["margin_nm"])["joint"]))
    errors = {key:max(rows,key=lambda row:row[key]) for key in
              ("position_error_m","orientation_error_rad","payload_center_error_m")}
    return dict(**result,status="pass" if all(screen["passes"] for screen in screens) else "fail",
                site_count=len(rows),sampled_error_maxima=errors,load_screens=screens)


def study():
    spec = load_spec((ROOT/"embodiment-task-family-v1.json").read_bytes())
    paths = load_paths((ROOT/"embodiment-fixture-ik-v1.json").read_bytes())
    arms = {role:(choice["design_sha256"],arm) for role,choice,arm in frozen_arms()}
    if ({r:d for r,(d,_) in arms.items()} != spec["designs"] or
        paths["manifest_sha256"] != MANIFEST_SHA256 or tuple(t["task_id"] for t in paths["tasks"]) != DEVELOPMENT_IDS):
        raise ValueError("Frozen design or development roster mismatch")
    tasks = []
    definitions = {t["task_id"]:t for t in spec["tasks"] if t["split"] == "development"}
    for path in paths["tasks"]:
        task = definitions[path["task_id"]]
        if path["task_sha256"] != task["task_sha256"] or path["split"] != "development":
            raise ValueError("Unexpected development path")
        ends = [(k,task[k]["position_m"],task[k]["extrinsic_xyz_deg"]) for k in ("start","finish")]
        reference = waypoints(*ends, spec["reference"]["ik_intervals"]*spec["qualification"]["sampled_load_subdivisions_per_segment"])
        results = []
        for design in path["designs"]:
            expected, arm = arms[design["role"]]
            if design["design_sha256"] != expected:
                raise ValueError("Archived design mismatch")
            results.append(measure(arm,design,reference,spec))
        tasks.append(dict(task_id=task["task_id"],task_sha256=task["task_sha256"],designs=results))
    return dict(schema="daedalus.fixture_load.v1",split="development",ik_sha256=IK_SHA256,
                manifest_sha256=MANIFEST_SHA256,tasks=tasks,density_kg_m3=2700.,
                payload_center_tool_m=spec["controller"]["known_payload_center_tool_m"],
                limits_nm=spec["qualification"]["output_limits_nm"],subdivisions_per_segment=8,
                scope="Sampled ideal joint-output inverse dynamics and interpolated FK against independent Cartesian targets. "
                      "Each interior knot contributes both one-sided accelerations. No friction, contact or tracking replay.")


if __name__ == "__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
