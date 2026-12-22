"""Compare two prescribed unloaded calibration transitions at a common clock."""
from itertools import combinations
import json

import numpy as np
from core.assembly import forward_kinematics
from physics.dynamics.equations import inverse_dynamics

from . import embodiment_behavior_clone_pose_design as design
from .embodiment_riser_branch_clearance import box
from .stock_interference import box_projection_margin

SOURCE = "embodiment-behavior-clone-pose-design-v1.json"
SOURCE_SHA = "bc3f46f3e35afbb44c63e232a4e8ef2f16bfa77c297bc86319966865a072865c"
DURATION_S = 2.
INTERVALS = 192


def ground_gap(shape):
    center, axes, half = shape
    return float(center[1] - abs(axes[1]) @ half)


def boxes(arm, q, names):
    frames = forward_kinematics(arm, q).link_transforms
    result = {}
    for name in names:
        link = arm.link(name)
        section = link.genome.section
        result[name] = box(frames[name], [link.length_m, section.outer_height_m, section.outer_width_m])
    # A vertical pedestal joins the base origin and the shoulder on this chain.
    # Use the same width/height and retain the stock +X envelope as a sensitivity check.
    base = arm.link(names[0])
    sec = base.genome.section
    frame = frames[names[0]]
    center = frame[:3, 3] + frame[:3, 1]*base.length_m/2
    pedestal = (center, frame[:3, :3], np.array([sec.outer_height_m, base.length_m, sec.outer_width_m])/2)
    if not np.allclose(2*center-frame[:3, 3], frames[names[1]][:3, 3], atol=1e-12, rtol=0):
        raise ValueError("Pedestal top differs from shoulder origin")
    return result, pedestal


def assess(arm, a, b, *, duration=DURATION_S, intervals=INTERVALS):
    if not np.isfinite(duration) or duration <= 0 or type(intervals) is not int or intervals < 1:
        raise ValueError('Expected a positive finite duration and positive integer interval count')
    joints = arm.actuated_joints()
    names = [j.child for j in joints]
    travel = [min(min(x, y)-j.lower_limit, j.upper_limit-max(x, y)) for j, x, y in zip(joints, a, b, strict=True)]
    worst = {}
    failures = {}
    def record(channel, margin, witness, passes):
        if channel not in worst or margin < worst[channel]["margin"]:
            worst[channel] = dict(margin=float(margin), **witness)
        if not passes and channel not in failures:
            failures[channel] = dict(margin=float(margin), **witness)
    for tick in range(intervals+1):
        u = tick/intervals
        q, v, acc = design.fb.dynamics.quintic(a, b, u, duration)
        tau = inverse_dynamics(arm, q, v, acc, design.prior.DENSITY)
        i = int(np.argmax(abs(tau)))
        margin = design.fb.dynamics.LIMIT_NM - abs(tau[i])
        witness = dict(tick=tick, time_s=u*duration)
        record("torque_nm", margin, dict(**witness, joint=joints[i].name, signed_nm=float(tau[i])), margin>=0)
        stock, pedestal = boxes(arm, q, names)
        for name in names[1:]:
            gap = ground_gap(stock[name])
            record("ground_m", gap, dict(**witness, link=name), gap>0)
        for i, j in combinations(range(len(names)), 2):
            if j == i+1:
                continue
            shapes = [(stock[names[i]], ("self_stock_m", "self_pedestal_m"))]
            if i == 0:
                shapes = [(stock[names[i]], ("self_stock_m",)), (pedestal, ("self_pedestal_m",))]
            for shape, channels in shapes:
                sat = box_projection_margin(*shape, *stock[names[j]])
                gap = sat["projection_margin_m"] - sat["roundoff_guard_m"]
                site = dict(**witness, pair=[names[i], names[j]], status=sat["status"])
                for channel in channels:
                    record(channel, gap, site, sat["status"] == "separated")
    return dict(start_q_rad=a.tolist(), end_q_rad=b.tolist(), minimum_continuous_travel_margin_rad=float(min(travel)),
                travel_limiting_joint=joints[int(np.argmin(travel))].name, worst=worst, first_failed_samples=failures,
                passes_primary=min(travel)>=0 and not any(k in failures for k in ("torque_nm", "ground_m", "self_pedestal_m")))


def study():
    frozen = design.fb.dynamics.load(SOURCE, SOURCE_SHA)
    _, _, _, _, known, plant, key = design.previous.matched.inputs()
    if frozen["plant_sha256"] != key or frozen["split"] != "development":
        raise ValueError("Calibration plant or split differs")
    a, b = [np.array(r["q_rad"]) for r in frozen["design"]["fit_measurements"]]
    mirror = b.copy()
    mirror[1:3] *= -1
    rows = {}
    for name, target in (("selected_negative", b), ("mirrored_positive", mirror)):
        row = assess(plant, a, target)
        row["end_shoulder_sensitivity_nm_per_kg"] = float(design.prior.hold_model(known, target)[1][1])
        rows[name] = row
    return design.fb.bc.seal(dict(schema="daedalus.bc_pose_transition.v1", source_sha256=SOURCE_SHA,
        plant_sha256=key, split="development", duration_s=DURATION_S, sample_count=INTERVALS+1,
        torque_limit_nm=design.fb.dynamics.LIMIT_NM, payload_kg=0., cases=rows,
        scope="Direct unwrapped rest-to-rest joint quintics. Joint travel extrema occur at endpoints. "
              "Sampled rigid torque includes link inertia and gravity. Moving links are solid outer stock boxes "
              "along local +X. Compare a 90 mm square vertical pedestal from base to shoulder with the model's "
              "local +X base box for self-clearance. Adjacent joints and mounting contact with ground excluded. "
              "World Y=0 plane; positive signed gap required. Guarded separating-axis margins certify sampled "
              "box separation only. Geometry contact and negative ground margin describe synthetic envelopes. "
              "No continuous clearance or torque certificate, detailed joint solids, cables or hardware."))


if __name__ == "__main__":
    print(json.dumps(study(), sort_keys=True, indent=2, allow_nan=False))
