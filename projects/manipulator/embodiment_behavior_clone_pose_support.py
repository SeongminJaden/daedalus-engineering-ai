"""Raised-base geometry and task-frame checks on the frozen unloaded short arm."""
from itertools import combinations
import json

import numpy as np
from core.assembly import forward_kinematics
from geometry.cad_export.hollow_rect import build_solid
from geometry.cad_export.kernel import require_kernel
from . import embodiment_behavior_clone_pose_transition as prev

fb = prev.design.fb
SOURCE = "embodiment-behavior-clone-pose-transition-v1.json"
SOURCE_SHA = "7fedc2aa2b669ef2d52aed506de06e93e8e78b96cdbb9ec1266a5a28c42857be"
LIFT_M = .050


def base_frames(arm):
    """Read actual proximal-frame CAD bounds and compare them with shoulder location."""
    link = arm.link("base_column")
    section = link.genome.section
    kernel = require_kernel()
    solid = build_solid(link.length_m, section.outer_width_m, section.outer_height_m,
                        section.wall_thickness_m, kernel, link_frame=True)
    bounds = solid.bounding_box() if kernel.name == "build123d" else solid.val().BoundingBox()
    if kernel.name == "build123d":
        lower, upper = np.array(list(bounds.min))/1000, np.array(list(bounds.max))/1000
    else:
        lower = np.array([bounds.xmin, bounds.ymin, bounds.zmin])/1000
        upper = np.array([bounds.xmax, bounds.ymax, bounds.zmax])/1000
    shoulder = np.asarray(arm.actuated_joints()[1].origin)[:3, 3]
    center = (lower+upper)/2
    distal = center.copy()
    distal[0] = upper[0]
    if not np.allclose(upper-lower, [link.length_m, section.outer_height_m, section.outer_width_m], atol=1e-8):
        raise ValueError("Exported local stock dimensions changed")
    return dict(kernel=kernel.name, cad_local_bounds_m=[lower.tolist(), upper.tolist()],
                cad_distal_face_center_m=distal.tolist(), shoulder_origin_in_base_m=shoulder.tolist(),
                distal_center_to_shoulder_m=float(np.linalg.norm(shoulder-distal)))


def assess(arm, samples):
    names = [j.child for j in arm.ordered_joints()]
    worst = {}
    # The square riser occupies [-lift,0] in the original base frame. Rotate the
    # square to the common starting yaw and fix it there throughout both paths.
    _, start_pedestal = prev.boxes(arm, samples[0], names)
    c, axes, half = start_pedestal
    stand = (c-axes[:, 1]*(half[1]+LIFT_M/2), axes, np.array([half[0], LIFT_M/2, half[2]]))
    def record(key, margin, tick, **where):
        if key not in worst or margin < worst[key]["margin_m"]:
            worst[key] = dict(margin_m=float(margin), tick=tick, time_s=tick/96, **where)
    for tick, q in enumerate(samples):
        stock, pedestal = prev.boxes(arm, q, names)
        for name in names[1:]:
            record("moving_ground_original", prev.ground_gap(stock[name]), tick, link=name)
            sat = prev.box_projection_margin(*stand, *stock[name])
            record("stand_to_moving", sat["projection_margin_m"]-sat["roundoff_guard_m"], tick, link=name,
                   status=sat["status"])
        for i, j in combinations(range(len(names)), 2):
            if j <= i+1:
                continue
            for model in ("cad_stock", "kinematic_pedestal"):
                shape = pedestal if i==0 and model=="kinematic_pedestal" else stock[names[i]]
                sat = prev.box_projection_margin(*shape, *stock[names[j]])
                record(model, sat["projection_margin_m"]-sat["roundoff_guard_m"], tick,
                       pair=[names[i], names[j]], status=sat["status"])
    raised = worst["moving_ground_original"]["margin_m"]+LIFT_M
    return dict(samples=len(samples), worst=worst, raised_moving_ground_margin_m=raised,
                raised_kinematic_pedestal_screen_passes=min(raised,worst["stand_to_moving"]["margin_m"],
                                                             worst["kinematic_pedestal"]["margin_m"])>0,
                raised_cad_stock_self_separated=worst["cad_stock"]["margin_m"]>0)


def target_scores(tcp, goal):
    shift = np.array([0., LIFT_M, 0.])
    residual = np.asarray(tcp)-goal
    return dict(tcp_unraised_m=list(tcp), goal_unraised_m=list(goal), tcp_raised_m=(tcp+shift).tolist(),
                original_error_m=float(np.linalg.norm(residual)),
                translated_goal_error_m=float(np.linalg.norm(tcp+shift-(goal+shift))),
                fixed_goal_error_m=float(np.linalg.norm(residual+shift)))


def study():
    parent = fb.dynamics.load(SOURCE, SOURCE_SHA)
    baseline, _, pair, goal, _, arm, key = prev.design.previous.matched.inputs()
    name = prev.design.previous.POLICY
    knots = pair["policies"][name]["knots"]
    trajectory = fb.bc._digest([pair["design_sha256"], pair["task_id"], name, knots])
    if parent["plant_sha256"] != key or trajectory != baseline["short_trajectory_sha256"][name]:
        raise ValueError("Changed frozen inputs")
    mirror = parent["cases"]["mirrored_positive"]
    a,b = map(np.array, (mirror["start_q_rad"], mirror["end_q_rad"]))
    cal = [fb.dynamics.quintic(a,b,j/192,2.)[0] for j in range(193)]
    q = np.array([k["q_rad"] for k in knots])
    ref = []
    for i in range(145):
        seg = min(i//48, 2)
        ref.append(fb.dynamics.quintic(q[seg], q[seg+1], (i-seg*48)/48, .5)[0])
    if not np.array_equal(q[0],a):
        raise ValueError("Mismatched calibration and task start")
    paths = dict(mirrored_calibration=assess(arm,cal), learned_reference=assess(arm,ref))
    if paths["mirrored_calibration"]["worst"]["moving_ground_original"]["margin_m"] != mirror["worst"]["ground_m"]["margin"]:
        raise ValueError("Original calibration clearance changed")
    prior = prev.design.previous
    control = fb.dynamics.load(prior.CONTROL, prior.CONTROL_SHA)
    if control["variant_sha256"] != key or control["source_trajectory_sha256"][name] != trajectory:
        raise ValueError("Different archived controller or reference")
    run = control["cases"][name]["runs"][-1]
    endpoints = {kind:target_scores(forward_kinematics(arm,state).tool_position(), np.asarray(goal))
                 for kind,state in (("command",q[-1]), ("clean_tracked",run["final_q_rad"]))}
    if abs(endpoints["clean_tracked"]["original_error_m"]-run["endpoint_goal_error_m"])>1e-12:
        raise ValueError("Archived clean endpoint differs")
    return fb.bc.seal(dict(schema="daedalus.bc_pose_support.v1", source_sha256=SOURCE_SHA,
        tracked_source_sha256=prior.CONTROL_SHA, task_id=pair["task_id"], trajectory_sha256=trajectory,
        plant_sha256=key, lift_m=LIFT_M, geometry=base_frames(arm), paths=paths, endpoints=endpoints,
        scope="Rigid +Y translation of the entire arm with unchanged joint commands. A 90 mm square support "
              "joins the world floor to the lifted vertical pedestal. The +X stock CAD base intersects this "
              "stand at its mounting region and does not terminate at the shoulder. Its nonadjacent overlaps "
              "are retained as a separate diagnostic. Moving-link ground and nonadjacent outer-box checks "
              "sample prescribed motion at 96 Hz, including endpoints. Adjacent articulation, hardware, "
              "continuous clearance and tracking between archived endpoints remain unassessed. Uniform gravity "
              "and unchanged joint coordinates leave rigid joint dynamics invariant. Fixed targets are scored "
              "without retargeting."))


if __name__ == "__main__":
    print(json.dumps(study(), sort_keys=True, indent=2, allow_nan=False))
