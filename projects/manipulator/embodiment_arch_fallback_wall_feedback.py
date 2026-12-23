"""Paired timed direct-IK fallback across two forearm sections with unchanged feedback."""
import json

import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_arch_fallback_stock_interiors as segment
from . import embodiment_cartesian_arch_payload as dyn
from .embodiment_fixture_section_screen import section_arm

WALL = ("embodiment-arch-fallback-wall-samples-v1.json",
        "1ee271b4a43e566d0b1c3613ad9efc033f38872d98be7bdfff421a197f29c12b")


def common_duration(bounds):
    if not bounds or any(b["status"] != "bounded" for b in bounds):
        return None
    dt = 2 * max(b["minimum_common_segment_s"] for b in bounds)
    return dt if all(b["maximum_common_segment_s"] is None or dt <= b["maximum_common_segment_s"] for b in bounds) else None


def study():
    grid = segment.support.grid
    fixed = grid.fixed
    parent = fixed.load(*segment.SOURCE)
    wall = fixed.load(*WALL)
    route_file = grid.base.stock.SOURCE
    route = fixed.load(*route_file)
    arm = fixed.bc.build_arm()
    arm.tool_offset_m += route["extension_local_x_m"]
    arm.link("base_column").genome.section.outer_height_m = wall["base_outer_height_mm"] / 1000
    if (parent["design_sha256"] != fixed.bc._digest(arm.model_dump(mode="json")) or
            parent["design_sha256"] != wall["source_design_sha256"] or
            any(wall[k] != parent[k] for k in ("task","pair_id","target_sha256","policy_contract_sha256","seed_sha256")) or
            wall["sources"][segment.SOURCE[0]] != segment.SOURCE[1] or parent["sources"][route_file[0]] != route_file[1] or
            parent["policy_command"] is not None):
        raise ValueError("Design, fallback or route mismatch")
    before, after = parent["before"], parent["after"]
    trial = dict(rows=[dict(retained_q_rad=before["q_rad"],goal_m=before["rigid_xyz_m"],passes=True),
                       dict(retained_q_rad=after["q_rad"],goal_m=parent["target_m"],passes=parent["ik"]["success"])])
    models, cases = [], []
    for gauge in (2, 4):
        control, = (c for c in wall["candidates"] if c["wall_mm"] == gauge)
        variant = section_arm(arm, (50,70,gauge))
        design = fixed.bc._digest(variant.model_dump(mode="json"))
        if design != control["design_sha256"]:
            raise ValueError("Gauge identity changed")
        for state in (before, after):
            q = state["q_rad"]
            if (fixed.bc._digest(q) != state["q_sha256"] or
                    forward_kinematics(variant,q).tool_position().tolist() != state["rigid_xyz_m"]):
                raise ValueError("Fallback reference changed")
        models.append(variant)
        cases.append(dict(wall_mm=gauge, design_sha256=design, retiming=dyn.retime(variant,trial,0.), feedback=None))
    dt = common_duration([c["retiming"] for c in cases])
    if dt is not None:
        for variant, case in zip(models, cases, strict=True):
            run = dyn.simulate(variant, trial, dt, 0.)
            feedback = {k:run[k] for k in ("sites", "failure", "passes_all", "commands", "clipped_commands")}
            for key in ("requested_nm","applied_nm"):
                feedback["peak_absolute_" + key] = np.max(np.abs([cmd[key] for cmd in run["commands"]]), axis=0).tolist()
            case["feedback"] = feedback
    return dict(schema="daedalus.arch_fallback_wall_feedback.v1",sources=dict([segment.SOURCE,WALL,route_file]),
                **{k:parent[k] for k in ("task","pair_id","target_sha256","seed_sha256","policy_contract_sha256",
                                         "checkpoint_file_sha256","mode","policy_command","hull_violation_m")},
                reference=trial, reference_sha256=fixed.bc._digest(trial), duration_s=dt, cases=cases,
                protocol=dict(gains=[36,12], control_hz=40, plant_hz=800, integration="explicit midpoint",
                              feedforward="hold-end position targeted", initial_velocity_rad_s=[0.]*6,
                              torque_cap_nm=10, target_tolerance_m=.001, payload_kg=0, dynamics_density_kg_m3=2700,
                              timing="Twice the slower 21-sample inverse-dynamics minimum, subject to both upper bounds."),
                scope="Authored timing for a previously untimed supervisory direct-IK fallback. A common joint quintic "
                      "starts from the archived seed at rest. Geometry is matched between each plant and controller. "
                      "The existing dynamics density is 2700 kg/m³; prior static beam records use 2670 kg/m³. "
                      "No external tool wrench, contact, flexible-plant response, hardware or new policy inference.")


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, allow_nan=False))
