"""Incremental forearm demands along archived local TCP corrections under a common free couple."""
import json

import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_arch_tcp_step_budget as budget
from . import embodiment_route_couple_wall as wall

PATH = ("embodiment-arch-tcp-step-budget-v1.json",
        "10299f6f2f60c0a80b1beb159082ea5995258cf191a2fc3b0eea5471b3083344")
LOAD = ("embodiment-route-couple-wall-v1.json",
        "3337daf7464b07361cc0cfe61e8e49dc71264fa4946bb7af08b01b1c40abc274")


def demand(arm, q, moment, expected_xyz):
    pose = forward_kinematics(arm, q)
    tcp = pose.tool_position()
    if expected_xyz is not None and tcp.tolist() != expected_xyz:
        raise ValueError("Section FK differs from archived achieved position")
    root = pose.link_transforms["forearm"]
    link = arm.link("forearm")
    angle = wall.drift.response(link, root[:3,:3], moment)
    stress = wall.stresses(link, np.zeros(3), np.asarray(angle["moment_local_nm"]))
    # Pure end moment has constant curvature. End translation plus rotation of the
    # rigid distal offset equals rotation crossed with the TCP lever from midspan.
    midpoint = root[:3,3] + root[:3,0] * link.length_m / 2
    displacement = np.cross(angle["rotation_vector_base_rad"], tcp - midpoint)
    return dict(q_sha256=budget.base.fixed.bc._digest(q), peak_von_mises_pa=stress["peak_von_mises_pa"],
                rotation_rad=angle["total_angle_rad"], displacement_base_m=displacement.tolist(),
                tcp_displacement_m=float(np.linalg.norm(displacement)))


def study():
    load = budget.base.fixed.load
    trace = load(*PATH)
    source = load(*LOAD)
    protocol = load(*budget.diagnostic.SOURCE)
    bc = budget.base.fixed.bc
    moment = np.asarray(source["moment_base_nm"])
    rows = []
    for local in trace["rows"]:
        arm = bc._changed_forearm_length(bc.build_arm(), local["forearm_change_m"])
        arm.tool_offset_m += protocol["extension_local_x_m"]
        if bc._digest(arm.model_dump(mode="json")) != local["design_sha256"]:
            raise ValueError("Extended-TCP parent design differs")
        case, = (c for c in local["cases"] if c["cap_rad"] == .20)
        for gauge in wall.GAUGES_MM:
            variant = wall.section_arm(arm, (50,70,gauge))
            sha = bc._digest(variant.model_dump(mode="json"))
            if gauge == 4 and sha != local["design_sha256"]:
                raise ValueError("Reference section differs")
            for mode in budget.MODES:
                trial = case["results"][mode]
                samples = [demand(variant, local["seed_rad"], moment, None)]
                samples.extend(demand(variant, u["q_after_rad"], moment, u["achieved_m"]) for u in trial["updates"])
                peaks = {}
                for key in ("peak_von_mises_pa", "rotation_rad", "tcp_displacement_m"):
                    index = max(range(len(samples)), key=lambda i: samples[i][key])
                    peaks[key] = dict(value=samples[index][key], update=index)
                rows.append(dict(pair_id=local["pair_id"], task_id=local["task_id"], origin_m=local["origin_m"],
                                 site=local["site"], forearm_change_m=local["forearm_change_m"],
                                 motion_design_sha256=local["design_sha256"], section_design_sha256=sha,
                                 wall_mm=gauge, mode=mode, local_goal_pass=trial["passed"], peaks=peaks, samples=samples))
    return dict(schema="daedalus.arch_tcp_path_load.v1", sources=dict([PATH, LOAD, budget.diagnostic.SOURCE]),
                moment_base_nm=moment.tolist(), force_base_n=[0.,0.,0.], split=trace["split"], rows=rows,
                scope="Frozen 0.20 rad local corrections, sampled at entry (index 0) and after each update. "
                      "The source task's unit free couple is held fixed in base axes across all states. "
                      "Uniform clamped tube with rigid distal assembly; linear bending and closed-cell torsion. "
                      "No gravity, inertia, compliance feedback, material allowable or continuous motion assessment.")


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, allow_nan=False))
