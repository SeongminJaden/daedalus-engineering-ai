"""Apply the preregistered local full-pose IK and continuous joint-path gates to both risers."""
import json

from . import embodiment_transfer_fixture as fixture
from .embodiment_fixture_ik import ANG_TOL, POS_TOL, SEED, frozen_arms, screen, solve_path, waypoints
from .embodiment_fixture_section_screen import section_arm

MANIFEST = "embodiment-transfer-fixture-v1.json"
MANIFEST_SHA = "0df9a3ebf11b7625b44434b826cb2908b1004361b8c37f56a8c4fbca24ce6582"


def assets():
    manifest = fixture.load(MANIFEST, MANIFEST_SHA)
    protocol = fixture.load(fixture.PROTOCOL, fixture.PROTOCOL_SHA)
    for data, key in ((manifest, "spec_sha256"), (protocol, "protocol_sha256")):
        if fixture.digest({k:v for k,v in data.items() if k != key}) != data[key]:
            raise ValueError("Invalid canonical digest")
    if (manifest["source_sha256"][fixture.PROTOCOL] != fixture.PROTOCOL_SHA
            or manifest["protocol_sha256"] != protocol["protocol_sha256"]
            or manifest["split"] != "reserved" or len(manifest["tasks"]) != 2):
        raise ValueError("Manifest and locked protocol disagree")
    rules = protocol["qualification"]
    if (list(SEED), POS_TOL, ANG_TOL, 160) != (rules["ik_seed_q_rad"], rules["ik_position_limit_m"],
                                               rules["ik_orientation_limit_rad"], rules["ik_max_nfev_per_knot"]):
        raise ValueError("Frozen IK configuration differs from solver")
    return manifest, protocol


def kinematic_identity(arm):
    tip = arm.tip_link()
    return dict(joints=[j.model_dump(mode="json") for j in arm.ordered_joints()], tip=tip.name,
                tool_offset_from_tip_origin_m=tip.length_m + arm.tool_offset_m)


def qualify(arm, task, reference, rules, cases):
    if task["task_sha256"] != fixture.digest({k:v for k,v in task.items() if k != "task_sha256"}):
        raise ValueError("Task identity mismatch")
    poses = [(k, task[k]["position_m"], task[k]["extrinsic_xyz_deg"]) for k in ("start", "finish")]
    targets = waypoints(*poses, reference["ik_intervals"])
    knots = solve_path(arm, targets)
    verdict = screen(arm, knots, reference["transfer_s"], rules["speed_limit_rad_s"], rules["acceleration_limit_rad_s2"])
    passed = verdict["status"] == "pass"
    return dict(task_id=task["task_id"], task_sha256=task["task_sha256"], reference=targets, waypoints=knots,
                solved_knots=sum(k["solved"] for k in knots), kinematics=verdict, kinematic_pass=passed,
                assigned_cases=len(cases), kinematically_eligible_cases=len(cases) if passed else 0,
                excluded_cases=0 if passed else len(cases), exclusion_reason=None if passed else verdict["status"])


def study():
    manifest, protocol = assets()
    embodiment = protocol["embodiment"]
    (_, choice, base), = (item for item in frozen_arms() if item[0] == "candidate")
    if choice["design_sha256"] != embodiment["reference_candidate_sha256"]:
        raise ValueError("Candidate arm identity mismatch")
    dims = embodiment["forearm_outer_width_height_mm"]
    nominal = section_arm(base, (*dims, embodiment["nominal_wall_mm"]))
    identity = kinematic_identity(nominal)
    cases = protocol["evaluation_cells_per_target"]
    walls = sorted({c[field] for c in cases for field in
                    ("physical_wall_mm", "torque_wall_mm", "predictor_and_estimator_wall_mm")})
    if any(kinematic_identity(section_arm(base, (*dims, wall))) != identity for wall in walls):
        raise ValueError("Section variants do not share joint and tool kinematics")
    rows = [qualify(nominal,t,manifest["reference"],protocol["qualification"],cases) for t in manifest["tasks"]]
    return dict(schema="daedalus.transfer_qualification.v1", split=manifest["split"],
                source_sha256={MANIFEST:MANIFEST_SHA, fixture.PROTOCOL:fixture.PROTOCOL_SHA},
                spec_sha256=manifest["spec_sha256"], protocol_sha256=protocol["protocol_sha256"],
                reference_candidate_sha256=choice["design_sha256"], kinematic_identity_sha256=fixture.digest(identity),
                verified_kinematically_identical_wall_mm=walls, tasks=rows,
                assigned_cases=sum(r["assigned_cases"] for r in rows),
                kinematically_eligible_cases=sum(r["kinematically_eligible_cases"] for r in rows),
                excluded_cases=sum(r["excluded_cases"] for r in rows), controller_cases_executed=0,
                scope="Full-pose residuals checked at 13 knots per target. Travel, speed and acceleration extrema "
                      "checked on each continuous centered-slope cubic Hermite piece only after all knots solve. "
                      "Local IK failure remains unresolved. Loads, compensated commands and tracking are unassessed.")


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, sort_keys=True, allow_nan=False))
