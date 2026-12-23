"""Timed primary-action replays and instantaneous beam demands on the gated arch probe roster."""
import json
import math
from collections import defaultdict

import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_arch_nullspace_rotation as lineage
from . import embodiment_arch_fallback_wall_feedback as timing

RECEIPT = ("embodiment-arch-nullspace-rotation-v1.json","35e7cfadce9bc63cdd9784f25de93dd7b0b15763607a3d52a038e12f180c314e")


def study():
    grid = lineage.support.grid
    fixed = grid.fixed
    registry = fixed.load(*lineage.MAP)
    receipt = fixed.load(*RECEIPT)
    route_file = grid.base.stock.SOURCE
    route = fixed.load(*route_file)
    if (receipt["task"] != registry["task"] or registry["task"]["split"] != "held_out" or
            receipt["sources"][lineage.MAP[0]] != lineage.MAP[1] or registry["sources"][route_file[0]] != route_file[1]
            or fixed.bc._digest(registry["policy"]) != receipt["contract_sha256"]):
        raise ValueError("Changed source, split or checkpoint")
    pairs, groups = [], defaultdict(list)
    for validated in receipt["pairs"]:
        case, = (c for c in registry["cases"] if c["design_sha256"] == validated["design_sha256"])
        arm = fixed.bc._changed_forearm_length(fixed.bc.build_arm(),case["forearm_change_m"])
        arm.tool_offset_m += route["extension_local_x_m"]
        if fixed.bc._digest(arm.model_dump(mode="json")) != case["design_sha256"]:
            raise ValueError("Plant differs from registered inference design")
        rows = []
        for site, verified in zip(case["sites"],validated["sites"],strict=True):
            if any(site[k] != verified[k] for k in ("target_sha256","status","name")):
                raise ValueError("Gate or target identity mismatch")
            row = dict(name=site["name"],target_sha256=site["target_sha256"],goal_m=site["goal_m"],
                       gate=site["status"],response_sha256=verified["response_sha256"],trial=None,retiming=None,
                       duration_s=None,execution=None)
            rows.append(row)
            if site["status"] == "abstained":
                if any(site[k] is not None for k in ("request","response","increment")):
                    raise ValueError("Abstained site contains command")
                continue
            primary = site["increment"]
            response = site["response"]
            if (not site["inside_training_displacement_hull"] or fixed.bc._digest(response) != verified["response_sha256"]
                    or fixed.bc._digest(primary["q_before_rad"]) != case["seed_sha256"]
                    or primary["q_after_rad"] != verified["comparison"]["primary"]["q_rad"]):
                raise ValueError("Issued primary action or start differs")
            trial = dict(rows=[dict(retained_q_rad=primary["q_before_rad"],goal_m=site["request"]["tool_xyz"],passes=True),
                               dict(retained_q_rad=primary["q_after_rad"],goal_m=site["goal_m"],passes=True)])
            row.update(trial=trial, trial_sha256=fixed.bc._digest(trial),
                       command_target_m=response["command_target_xyz_m"],kinematic_goal_error_m=site["error_m"],
                       retiming=timing.dyn.retime(arm,trial,0.))
            groups[site["target_sha256"]].append((arm,row))
        pairs.append(dict(**{k:case[k] for k in ("pair_id","design_sha256","seed_sha256","forearm_change_m")},
                          section=timing.dyn.structure.section(arm), rows=rows))
    for group in groups.values():
        if len(group) != 2:
            raise ValueError("Incomplete two-design issued-action pair")
        dt = timing.common_duration([row["retiming"] for _,row in group])
        for arm,row in group:
            row["duration_s"] = dt
            if dt is None:
                continue
            run = timing.dyn.simulate(arm,row["trial"],dt,0.)
            simulation = dict(run)
            simulation["peak_absolute_applied_nm"] = np.max(np.abs([c["applied_nm"] for c in run["commands"]]), axis=0).tolist()
            simulation.update(terminal_tcp_m=None,command_error_m=None,reference_joint_endpoint_fk_error_m=None)
            if run["failure"] is None:
                end = grid.approach.measurements(arm,row["trial"],dt,run)[-1]["tcp_m"]
                reference_tip = forward_kinematics(arm,row["trial"]["rows"][-1]["retained_q_rad"]).tool_position()
                simulation.update(terminal_tcp_m=end,command_error_m=math.dist(end,row["command_target_m"]),
                                  reference_joint_endpoint_fk_error_m=math.dist(end,reference_tip))
            row["execution"] = simulation
    return dict(schema="daedalus.arch_issued_action_feedback.v1",sources=dict([RECEIPT,lineage.MAP,route_file]),
                task=receipt["task"],contract_sha256=receipt["contract_sha256"],
                checkpoint_file_sha256=registry["policy"]["checkpoint_file_sha256"],pairs=pairs,
                protocol=dict(control_hz=40,plant_hz=800,kp=36,kd=12,clamp_nm=10,density_kg_m3=2700,payload_kg=0,
                              goal_tolerance_m=.001,retiming_samples=21,schedule="Twice slower sampled minimum per paired target"),
                scope="Previously reused synthetic held-out arch origin. Archived issued single-step joint endpoints "
                      "are executed independently from rest using a newly timed quintic, matched design controller "
                      "and rigid plant. Goal scoring uses the task target. Command scoring uses the clone's emitted "
                      "Cartesian target. Beam results are sampled effective-load root corner normal stress and transverse "
                      "forearm-tip displacement, uncoupled from the rigid plant. No external wrench, structural allowable, "
                      "collision, hardware or carried multi-waypoint result.")


if __name__ == "__main__":
    print(json.dumps(study(),indent=2,allow_nan=False))
