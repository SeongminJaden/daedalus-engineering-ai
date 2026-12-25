"""Fit an isotropic command gain on original training rows and audit two saved requests."""
from collections import defaultdict
import json
import math

import numpy as np

from . import embodiment_arch_clone_residual_transfer as previous

bc, gate = previous.bc, previous.gate
ARCH_SHA = "0a3b02603b99c8361b6b0f32fa783100b84bfb4669afb1016284bad8ff48cf8d"
SHELF = gate.data / "embodiment-arch-choice-shelf-validation-v1.json"
SHELF_SHA = "7c5c88ac5694c61749a59bf2148084856405df9d31cbc1cd88463879ef58fbad"
ARCHIVE = gate.data / "embodiment-radial-gain-transfer-v1.json"


def fit(train):
    bc.verify(train)
    if ("synthetic_training" not in train["permitted_use"]
            or any(e["task"]["split"] != "train" or e["task"]["family"] not in {"terrace", "dogleg"}
                   for e in train["episodes"])):
        raise ValueError("Unauthorized training split or family")
    gains = defaultdict(list)
    rows = []
    radii = []
    for episode in train["episodes"]:
        task = episode["task"]
        for index, sample in enumerate(episode["samples"]):
            x = np.subtract(sample["goal_xyz"], sample["tool_xyz"])
            radius = float(np.linalg.norm(x))
            y = np.asarray(sample["action_m"])
            if radius <= 0 or not math.isfinite(radius) or not np.isfinite(y).all():
                raise ValueError("Invalid training displacement")
            gain = float(x @ y / (x @ x))
            gains[round(radius, 12)].append(gain)
            radii.append(radius)
            rows.append(dict(task_id=task["task_id"], family=task["family"], index=index,
                             sample_sha256=bc._digest(sample), transverse_error_m=float(np.linalg.norm(y-gain*x))))
    return dict(schema="daedalus.radial_gain_policy.v1", knots_m=sorted(gains),
                gains=[math.fsum(gains[k])/len(gains[k]) for k in sorted(gains)],
                support_m=[min(radii), max(radii)], train_content_sha256=train["content_sha256"],
                teacher_sha256=train["teacher_sha256"], training_rows=rows)


def predict(model, tool, goal):
    delta = np.subtract(goal, tool)
    if delta.shape != (3,) or not np.isfinite(delta).all():
        raise ValueError("Expected finite XYZ displacement")
    radius = float(np.linalg.norm(delta))
    low, high = model["support_m"]
    distance = max(low-radius, radius-high)
    command = None
    if distance <= 0:
        gain = np.interp(radius, model["knots_m"], model["gains"])
        command = (tool + gain*delta).tolist()
    return dict(radius_m=radius, signed_radial_distance_m=distance, command_m=command,
                status="issued" if command is not None else "abstained_outside_radial_support",
                goal_error_m=math.dist(command, goal) if command is not None else None)


def audit():
    train = previous.pinned(gate.data/bc.TRAIN, gate.prior.TRAIN_FILE_SHA)
    model = fit(train)
    model_sha = bc._digest(model)
    arch = previous.pinned(previous.ARCHIVE, ARCH_SHA)
    shelf = previous.pinned(SHELF, SHELF_SHA)
    control = arch["rows"][0]
    site = shelf["result"]["sites"][0]
    if (shelf["adapted_sha256"] != arch["model_sha256"] or site["request"]["model_sha256"] != arch["model_sha256"]
            or arch["model"]["train_sha256"] != model["train_content_sha256"]):
        raise ValueError("Inconsistent comparator lineage")
    cases = [(arch["family"], arch["split"], control["task_id"], control["request"], control["adapted"]),
             (shelf["task"]["family"], shelf["task"]["split"], shelf["task"]["task_id"], site["request"], site["decision"])]
    rows = []
    for family, split, task_id, request, prior in cases:
        if split != "held_out" or any(r["family"] == family or r["task_id"] == task_id for r in model["training_rows"]):
            raise ValueError("Training/evaluation overlap")
        tool, goal = request["tool_xyz"], request["goal_xyz"]
        original = gate.gated_infer(gate.adapter.make_request(tool, goal))
        rows.append(dict(family=family, split=split, task_id=task_id, tool_m=tool, goal_m=goal,
                         request_sha256=bc._digest(request), frozen_clone=original, frozen_residual=prior,
                         radial_policy=predict(model, tool, goal), teacher_command=None, tracking_error_m=None))
    return dict(schema="daedalus.radial_gain_transfer.v1", model=model, model_sha256=model_sha, rows=rows,
                sources={bc.TRAIN:gate.prior.TRAIN_FILE_SHA, previous.ARCHIVE.name:ARCH_SHA, SHELF.name:SHELF_SHA,
                         bc.CHECKPOINT:arch["checkpoint_file_sha256"]},
                frozen_residual_model_sha256=arch["model_sha256"], scope="Reused synthetic requests; command-only evaluation")


if __name__ == "__main__":
    print(json.dumps(audit(), sort_keys=True, indent=2, allow_nan=False))
