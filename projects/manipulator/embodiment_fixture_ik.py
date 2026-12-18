"""Qualify only the frozen panel-row development knots and their interpolating joint paths."""
import hashlib
import json

from .embodiment_path import ANG_TOL, POS_TOL, SEED, frozen_arms, screen, solve_path, waypoints
from .embodiment_task_family import digest
from .embodiment_tasks import ROOT

MANIFEST_SHA256 = "9ab4b01ea70b0a3da0b987efc58a39dad2f021b7be5b9759596a47eb4336aa20"
DEVELOPMENT_IDS = ("panel_rows-01","panel_rows-02")


def load_spec(raw):
    if hashlib.sha256(raw).hexdigest()!=MANIFEST_SHA256:
        raise ValueError("Fixture manifest file digest mismatch")
    spec = json.loads(raw)
    if digest({k:v for k,v in spec.items() if k!="spec_sha256"})!=spec["spec_sha256"]:
        raise ValueError("Canonical spec digest mismatch")
    return spec


def evaluate_task(task,spec,arms):
    if task["split"]!="development" or task["lineage"]!="panel_rows-v1" or task["task_id"] not in DEVELOPMENT_IDS:
        raise ValueError("Only preregistered panel-row development tasks are eligible")
    if digest({k:v for k,v in task.items() if k!="task_sha256"})!=task["task_sha256"]:
        raise ValueError("Task digest mismatch")
    poses = [(k,task[k]["position_m"],task[k]["extrinsic_xyz_deg"]) for k in ("start","finish")]
    reference = waypoints(*poses,spec["reference"]["ik_intervals"])
    settings = spec["qualification"]
    designs = []
    for role,choice,arm in arms:
        knots = solve_path(arm,reference)
        verdict = screen(arm,knots,spec["reference"]["transfer_s"],settings["speed_limit_rad_s"],
                         settings["acceleration_limit_rad_s2"])
        designs.append(dict(role=role,design_sha256=choice["design_sha256"],waypoints=knots,
                            solved_knots=sum(r["solved"] for r in knots),kinematics=verdict))
    return dict(task_id=task["task_id"],task_sha256=task["task_sha256"],split=task["split"],
                lineage=task["lineage"],reference=reference,designs=designs)


def study():
    spec = load_spec((ROOT/"embodiment-task-family-v1.json").read_bytes())
    arms = list(frozen_arms())
    if len(arms)!=2 or {role:choice["design_sha256"] for role,choice,_ in arms}!=spec["designs"]:
        raise ValueError("Both frozen designs must match the manifest before IK")
    settings = spec["qualification"]
    if (list(SEED),POS_TOL,ANG_TOL,160)!=(settings["ik_seed_q_rad"],settings["ik_position_limit_m"],
                                          settings["ik_orientation_limit_rad"],settings["ik_max_nfev_per_knot"]):
        raise ValueError("Frozen IK settings differ from solver configuration")
    selected = [t for t in spec["tasks"] if t["split"]=="development"]
    if tuple(t["task_id"] for t in selected)!=DEVELOPMENT_IDS:
        raise ValueError("Unexpected development roster")
    results = [evaluate_task(task,spec,arms) for task in selected]
    return dict(schema="daedalus.fixture_ik.v1",manifest_sha256=MANIFEST_SHA256,spec_sha256=spec["spec_sha256"],
                split="development",tasks=results,
                scope="Position and orientation at prescribed knots. Travel, speed and acceleration extrema "
                      "on all Hermite pieces including both one-sided accelerations when every knot solves. "
                      "Load, tracking and dwell remain unassessed.")


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
