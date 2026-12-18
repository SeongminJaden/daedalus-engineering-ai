"""Frozen reserved slot IK, continuous joint kinematics and sampled rigid load qualification."""
import json

from .embodiment_fixture_ik import ANG_TOL, MANIFEST_SHA256, POS_TOL, ROOT, SEED, digest, frozen_arms, load_spec
from .embodiment_fixture_load import measure
from .embodiment_fixture_integral_stations import frozen
from .embodiment_fixture_selection import study as development_selection
from .embodiment_path import screen, solve_path, waypoints

SELECTION_SHA256 = "7a4abca8cc3e2268bcefaa82fded56a410bb72a34f799ad939d2c48ced781d33"
RESERVED_IDS = ("staggered_slots-01","staggered_slots-02")


def evaluate(task,spec,arms):
    if task["split"]!="reserved" or task["lineage"]!="staggered_slots-v1" or task["task_id"] not in RESERVED_IDS:
        raise ValueError("Expected a frozen reserved slot")
    if task["task_sha256"]!=digest({k:v for k,v in task.items() if k!="task_sha256"}):
        raise ValueError("Reserved task digest mismatch")
    settings=spec["qualification"]
    segments=spec["reference"]["ik_intervals"]
    ends=[(k,task[k]["position_m"],task[k]["extrinsic_xyz_deg"]) for k in ("start","finish")]
    knots=waypoints(*ends,segments)
    samples=waypoints(*ends,segments*settings["sampled_load_subdivisions_per_segment"])
    records=[]
    for role,choice,arm in arms:
        solved=solve_path(arm,knots)
        kinematics=screen(arm,solved,spec["reference"]["transfer_s"],settings["speed_limit_rad_s"],
                          settings["acceleration_limit_rad_s2"])
        row=dict(role=role,design_sha256=choice["design_sha256"],waypoints=solved,
                 solved_knots=sum(s["solved"] for s in solved),kinematics=kinematics)
        loads=measure(arm,row,samples,spec)
        records.append(dict(**row,loads=loads,qualified_for_replay=kinematics["status"]=="pass" and loads["status"]=="pass"))
    return dict(task_id=task["task_id"],task_sha256=task["task_sha256"],lineage=task["lineage"],
                split=task["split"],reference=knots,designs=records)


def study():
    lock=frozen("embodiment-fixture-selection-v1.json",SELECTION_SHA256)
    if lock!=development_selection():
        raise ValueError("Development evidence does not reproduce the frozen selection")
    spec=load_spec((ROOT/"embodiment-task-family-v1.json").read_bytes())
    arms=list(frozen_arms())
    expected={lock["selected_design_sha256"],lock["reference_design_sha256"]}
    if ({r:c["design_sha256"] for r,c,_ in arms}!=spec["designs"] or set(spec["designs"].values())!=expected
            or lock["evaluation"]["manifest_sha256"]!=MANIFEST_SHA256):
        raise ValueError("Frozen arm identity or manifest mismatch")
    q=spec["qualification"]
    if (list(SEED),POS_TOL,ANG_TOL,160)!=(q["ik_seed_q_rad"],q["ik_position_limit_m"],
                                         q["ik_orientation_limit_rad"],q["ik_max_nfev_per_knot"]):
        raise ValueError("IK settings differ from frozen protocol")
    tasks=[t for t in spec["tasks"] if t["split"]=="reserved"]
    if tuple(t["task_id"] for t in tasks)!=RESERVED_IDS:
        raise ValueError("Unexpected reserved roster")
    return dict(schema="daedalus.fixture_reserved.v1",split="reserved",selection_sha256=SELECTION_SHA256,
                criteria_and_design_sha256=lock["criteria_and_design_sha256"],manifest_sha256=MANIFEST_SHA256,
                spec_sha256=spec["spec_sha256"],selected_design_sha256=lock["selected_design_sha256"],
                reference_design_sha256=lock["reference_design_sha256"],qualification=q,
                transfer_s=spec["reference"]["transfer_s"],density_kg_m3=2700.,
                payload_center_tool_m=spec["controller"]["known_payload_center_tool_m"],
                tasks=[evaluate(t,spec,arms) for t in tasks],closed_loop_status="unassessed",
                scope="Per-knot local IK; continuous Hermite travel/speed/acceleration qualification. "
                      "Ideal output torques sampled for 0.50/0.55 kg loads with both internal knot sides.")


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
