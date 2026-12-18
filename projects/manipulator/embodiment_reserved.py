"""Replay the four preregistered comparisons and retain every pass or failure."""
from dataclasses import replace
import hashlib
import json

from .arm import build_arm,starting_sections
from .embodiment_pilot import _digest
from .embodiment_policy import load_policy
from .embodiment_selection import select
from .embodiment_settling import settling_rows
from .embodiment_structure import forearm_screen
from .embodiment_tasks import MANIFEST, ROOT, audit
from .startup_torque import _changed_forearm_length


FROZEN_SHA256 = "f40fbbce410d51e7c7adec50f95e9cff8a8cb2bd69ad8c55c0288bbf36ff7814"


def reserved_rows(selection=ROOT/"embodiment-selection-v1.json"):
    raw = selection.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=FROZEN_SHA256:
        raise ValueError("Frozen selection digest mismatch")
    frozen = json.loads(raw)
    if frozen!=select():
        raise ValueError("Development selection does not reproduce")
    ledger = audit()
    policy = ROOT/"embodiment-policy-v1.json"
    if ledger["manifest_sha256"]!=frozen["manifest_sha256"] or load_policy(policy)[0]["content_sha256"]!=frozen["policy_sha256"]:
        raise ValueError("Frozen policy or manifest mismatch")
    thresholds = frozen["thresholds"]
    for task in ledger["tasks"]:
        if task["split"]!="held_out":
            continue
        for role in ("candidate","baseline"):
            choice = frozen[role]
            sections = starting_sections()
            sections["forearm"] = replace(sections["forearm"],wall_thickness_m=choice["wall_mm"]/1000)
            reference = build_arm(sections)
            delta = choice["forearm_change_m"]
            arm = _changed_forearm_length(reference,delta)
            if _digest(arm.model_dump(mode="json"))!=choice["design_sha256"]:
                raise ValueError("Frozen design differs from generated model")
            motion, = settling_rows(policy,MANIFEST.with_name(task["demo_id"]+".json"),thresholds["dt_s"],
                thresholds["hold_s"],thresholds["speed_tolerance_rad_s"],thresholds["required_consecutive"],
                "held_out",thresholds["dynamic_limits_nm"],reference,
                length_changes=(delta,),strategies=(choice["braking"],))
            if (motion["demo_sha256"]!=task["content_sha256"] or motion["design_sha256"]!=choice["design_sha256"]
                    or motion["policy_sha256"]!=frozen["policy_sha256"]):
                raise ValueError("Evaluation identity differs from frozen inputs")
            structure = forearm_screen(arm,thresholds["tip_load_n"],thresholds["stress_limit_pa"],thresholds["deflection_limit_m"])
            yield dict(schema="daedalus.reserved_evaluation.v1",role=role,task=task,selection_sha256=FROZEN_SHA256,
                       row_id=_digest([FROZEN_SHA256,role,motion["row_id"],structure]),
                       motion=motion,structure=structure,combined_pass=motion["settled_and_sampled_torque_pass"] and structure["passes"])


if __name__=="__main__":
    for row in reserved_rows():
        print(json.dumps(row,sort_keys=True,allow_nan=False))
