"""Locked feedback evaluation of reserved slot 01 with both arms and common origins."""
from concurrent.futures import ProcessPoolExecutor
import json

from .embodiment_fixture_ik import MANIFEST_SHA256, ROOT, digest, frozen_arms, load_spec
from .embodiment_fixture_integral_stations import INTEGRAL_RULE_SHA256, RULE, frozen
from .embodiment_fixture_refit_phase import run_loaded
from .embodiment_fixture_reserved import SELECTION_SHA256

ARCHIVE_SHA256 = "85c4f6cb014e534827934b29eeec38c1fa75a24aef5f0fc81ae672bec8c7be3c"
TASK = "staggered_slots-01"
ROLES = ("candidate","baseline")
PHASES = (0.,.5)


def inputs(role,task_id=TASK):
    if task_id not in (TASK,"staggered_slots-02"):
        raise ValueError("Expected a locked reserved slot")
    if role not in ROLES:
        raise ValueError("Expected a locked arm")
    qualified=frozen("embodiment-fixture-reserved-v1.json",ARCHIVE_SHA256)
    lock=frozen("embodiment-fixture-selection-v1.json",SELECTION_SHA256)
    spec=load_spec((ROOT/"embodiment-task-family-v1.json").read_bytes())
    if (qualified["selection_sha256"]!=SELECTION_SHA256 or qualified["manifest_sha256"]!=MANIFEST_SHA256 or
            qualified["criteria_and_design_sha256"]!=lock["criteria_and_design_sha256"] or
            digest(RULE)!=INTEGRAL_RULE_SHA256 or lock["evaluation"]["integrated_protocol_sha256"]!=INTEGRAL_RULE_SHA256):
        raise ValueError("Reserved evaluation lock mismatch")
    task=next(t for t in spec["tasks"] if t["task_id"]==task_id)
    path=next(t for t in qualified["tasks"] if t["task_id"]==task_id)
    if task["split"]!="reserved" or task["task_sha256"]!=path["task_sha256"] or path["lineage"]!=task["lineage"]:
        raise ValueError("Reserved task mismatch")
    design=next(d for d in path["designs"] if d["role"]==role)
    _,choice,arm=next(r for r in frozen_arms() if r[0]==role)
    expected=lock["selected_design_sha256" if role==lock["selected_role"] else "reference_design_sha256"]
    if not expected==design["design_sha256"]==choice["design_sha256"]==spec["designs"][role]:
        raise ValueError("Frozen design mismatch")
    return arm,task,design


def case(key, *, task_id=None):
    role,p=key
    if p not in PHASES:
        raise ValueError("Expected a locked common grid origin")
    arm,task,design=inputs(role) if task_id is None else inputs(role,task_id)
    base=dict(role=role,task_id=task["task_id"],task_sha256=task["task_sha256"],design_sha256=design["design_sha256"],
              common_velocity_phase=p,kinematic_status=design["kinematics"]["status"],load_status=design["loads"]["status"])
    if not design["qualified_for_replay"]:
        return dict(**base,status="unassessed_qualification_failed",passed_sampled_task=False)
    result=run_loaded(role,True,arm,task,design,p,p,None,True)
    keys=("first_fit","hold_fit","prehold_evidence","status","elapsed_s","stop_joints","clip_counts",
          "peak_requested_nm","transfer_samples","transfer_position_rms_m","transfer_orientation_rms_rad",
          "at_2s","criterion","at_4s","passed_sampled_task")
    return dict(**base,**{k:result[k] for k in keys})


def study():
    with ProcessPoolExecutor(max_workers=4) as pool:
        cases=list(pool.map(case,[(r,p) for r in ROLES for p in PHASES]))
    return dict(schema="daedalus.fixture_slot.v1",split="reserved",task_id=TASK,selection_sha256=SELECTION_SHA256,
                manifest_sha256=MANIFEST_SHA256,qualification_sha256=ARCHIVE_SHA256,integrated_rule_sha256=INTEGRAL_RULE_SHA256,
                assigned=len(cases),passed=sum(r["passed_sampled_task"] for r in cases),cases=cases,
                pending_task="staggered_slots-02",scope="First reserved slot only, locked 12-interval early and "
                "48-interval time-integrated hold fits at both common velocity origins.")


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
