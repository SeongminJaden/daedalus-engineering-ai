"""Complete reserved evaluation with only the second slot simulated."""
from concurrent.futures import ProcessPoolExecutor
import json

from .embodiment_fixture_slot import (ARCHIVE_SHA256, INTEGRAL_RULE_SHA256, MANIFEST_SHA256, PHASES,
                                      ROLES, SELECTION_SHA256, TASK, case, frozen)

FIRST_SHA256="bf4c8324d932ef182ec68abd263184efef35a8d717e2a51db969a61b6007df68"
SECOND="staggered_slots-02"


def first_rows():
    archive=frozen("embodiment-fixture-slot-v1.json",FIRST_SHA256)
    expected=dict(selection_sha256=SELECTION_SHA256,qualification_sha256=ARCHIVE_SHA256,
                  integrated_rule_sha256=INTEGRAL_RULE_SHA256,manifest_sha256=MANIFEST_SHA256,
                  task_id=TASK,split="reserved")
    if any(archive[k]!=v for k,v in expected.items()):
        raise ValueError("First slot lock mismatch")
    return archive["cases"]


def second(key):
    return case(key,task_id=SECOND)


def summarize(rows):
    expected={(t,r,p) for t in (TASK,SECOND) for r in ROLES for p in PHASES}
    if len(rows)!=len(expected) or {(r["task_id"],r["role"],r["common_velocity_phase"]) for r in rows}!=expected:
        raise ValueError("Expected eight distinct reserved assignments")
    groups=[]
    for role in ROLES:
        arm=[r for r in rows if r["role"]==role]
        if len({r["design_sha256"] for r in arm})!=1:
            raise ValueError("Mixed arm identity")
        ends=[r["at_4s"] for r in arm if r.get("at_4s") is not None]
        dwell=[r["criterion"]["first_confirmed_s"] for r in arm if r.get("criterion",{}).get("ever_qualified")]
        groups.append(dict(role=role,assigned=len(arm),passed=sum(r["passed_sampled_task"] for r in arm),
                           confirmed=len(dwell),latest_confirmation_s=max(dwell,default=None),terminal_count=len(ends),
                           worst_terminal_position_m=max((e["position_norm_m"] for e in ends),default=None),
                           worst_terminal_orientation_rad=max((e["angle_rad"] for e in ends),default=None),
                           worst_transfer_position_rms_m=max((r["transfer_position_rms_m"] for r in arm
                               if "transfer_position_rms_m" in r),default=None),
                           peak_requested_nm=max((max(r["peak_requested_nm"]) for r in arm
                               if "peak_requested_nm" in r),default=None)))
    return groups


def study():
    rows=first_rows()
    with ProcessPoolExecutor(max_workers=4) as pool:
        rows=rows+list(pool.map(second,[(r,p) for r in ROLES for p in PHASES]))
    return dict(schema="daedalus.fixture_slots.v1",split="reserved",first_slot_sha256=FIRST_SHA256,
                manifest_sha256=MANIFEST_SHA256,selection_sha256=SELECTION_SHA256,qualification_sha256=ARCHIVE_SHA256,
                integrated_rule_sha256=INTEGRAL_RULE_SHA256,assigned=len(rows),passed=sum(r["passed_sampled_task"] for r in rows),
                by_arm=summarize(rows),cases=rows)


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
