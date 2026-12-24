"""Fit one generic XYZ clone on two registered training sources before reading the reused shelf entry."""
import json

import numpy as np
from scipy.spatial import ConvexHull
from core.assembly import forward_kinematics
from . import embodiment_shelf_clone_entry as entry
from . import embodiment_sequential_augmentation as lessons
from . import embodiment_sequential_policy_bundle as bundle

gate = entry.gate
bc = gate.adapter.bc
ENTRY_SHA = "53461a754c602b0c7541b064d81bc24ae7beae9a04131112a1573528d0ff1e11"
ARCHIVE = entry.ARCHIVE.with_name("embodiment-shelf-clone-training-v1.json")


def fit_train_only():
    original = bundle.pinned(gate.data / bc.TRAIN, gate.prior.TRAIN_FILE_SHA)
    parent = bundle.pinned(bundle.DEFAULT, bundle.BUNDLE_SHA)
    if original != bc.demonstrations() or "synthetic_training" not in original["permitted_use"]:
        raise ValueError("Unexpected original training permissions or records")
    source = lessons.source.panel.prior
    arm = source._changed_forearm_length(source.build_arm(), -.02)
    teacher = bc.teacher()
    extra = []
    for q, delta in zip(lessons.TRAIN_POSES, lessons.TRAIN_DELTAS, strict=True):
        tool = forward_kinematics(arm, q).tool_position()
        goal = tool + np.array(delta)
        extra.append(dict(split="train", q_rad=q, tool_xyz=tool.tolist(), goal_xyz=goal.tolist(),
                          action_m=(teacher["gain"]*(goal-tool)).tolist()))
    provenance = parent["provenance"]
    if (bundle.digest(extra) != provenance["added_training_records_sha256"]
            or teacher["content_sha256"] != provenance["teacher_sha256"]
            or provenance["training_file_sha256"] != gate.prior.TRAIN_FILE_SHA
            or bundle.digest(arm.model_dump(mode="json")) != parent["model"]["design_sha256"]):
        raise ValueError("Historical training lessons changed")
    rows = [s for ep in original["episodes"] for s in ep["samples"]] + extra
    x = np.array([np.subtract(s["goal_xyz"], s["tool_xyz"]) for s in rows])
    y = np.array([s["action_m"] for s in rows])
    weights = np.linalg.solve(x.T @ x + bc.RIDGE * np.eye(3), x.T @ y)
    model = dict(schema="daedalus.train_only_augmented_xyz.v1", mapping=gate.adapter.PROTOCOL["mapping"],
                 ridge_m2=bc.RIDGE, weights=np.round(weights,12).tolist(), support=np.unique(x,axis=0).tolist(),
                 observation=bc.OBSERVATION, action=bc.ACTION, training_sha256=bundle.digest(rows),
                 original_count=len(rows)-len(extra), extra_count=len(extra),
                 extra_training_sha256=bundle.digest(extra), training_arm_sha256=parent["model"]["design_sha256"],
                 teacher_sha256=teacher["content_sha256"])
    return model, rows


def issue(model, tool, goal):
    delta = gate.adapter.xyz(goal)-gate.adapter.xyz(tool)
    planes = ConvexHull(model["support"]).equations
    distance = float(np.max(planes[:,:3] @ delta + planes[:,3]))
    inside = distance <= gate.EPS_M
    return dict(max_signed_facet_distance_m=distance, tolerance_m=gate.EPS_M,
                status="issued" if inside else "abstained_outside_hull",
                command_target_xyz_m=(tool + delta @ np.array(model["weights"])).tolist() if inside else None)


def audit():
    model, rows = fit_train_only()
    saved = bundle.pinned(entry.ARCHIVE, ENTRY_SHA)
    req = saved["entry"]["request"]
    if (req != gate.adapter.make_request(req["tool_xyz"], req["goal_xyz"])
            or saved["split"] != "held_out" or saved["task"] != "shelf_lift"
            or any(s["goal_xyz"] in saved["authored_reference"]["goals_m"] for s in rows)
            or any(np.allclose(np.subtract(s["goal_xyz"],s["tool_xyz"]),
                               np.subtract(req["goal_xyz"],req["tool_xyz"]),rtol=0,atol=1e-12) for s in rows)):
        raise ValueError("Evaluation identity or training separation mismatch")
    baseline = gate.gated_infer(req)
    if baseline != saved["entry"]["decision"]:
        raise ValueError("Original gate mismatch")
    lesson = rows[model["original_count"]]
    tool = np.array(lesson["tool_xyz"])
    midpoint = (tool + 0.5*(np.array(lesson["goal_xyz"])-tool)).tolist()
    control_request = gate.adapter.make_request(tool.tolist(), midpoint)
    return dict(schema="daedalus.shelf_clone_training_entry.v1", model=model, model_sha256=bundle.digest(model),
                sources={**saved["sources"],entry.ARCHIVE.name:ENTRY_SHA,bundle.DEFAULT.name:bundle.BUNDLE_SHA},
                task=saved["task"], split=saved["split"], task_id=saved["source_task_id"],
                design_sha256=saved["design_sha256"], seed_q_rad=saved["entry"]["q_rad"],
                request=req, baseline=baseline, augmented=issue(model,req["tool_xyz"],req["goal_xyz"]),
                training_domain_control=dict(rule="half of first registered added displacement",
                    request=control_request, baseline=gate.gated_infer(control_request),
                    augmented=issue(model,tool.tolist(),midpoint)),
                remaining_sites_queried=0, policy_execution=None)


if __name__ == "__main__":
    print(json.dumps(audit(),indent=2,sort_keys=True,allow_nan=False))
