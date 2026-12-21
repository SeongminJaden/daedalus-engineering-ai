import copy
import json

import numpy as np
import pytest

from projects.manipulator import embodiment_behavior_clone as bc


def archived(name):
    return json.loads((bc.ROOT / name).read_text())


def test_training_lineage_and_disjoint_families():
    episodes = bc.demonstrations()
    assert episodes == archived(bc.TRAIN)
    groups = [{t["family"] for t in bc.tasks(split)} for split in bc.FAMILIES]
    assert all(not a & b for i,a in enumerate(groups) for b in groups[i+1:])
    paths = [t["xyz_m"] for split in bc.FAMILIES for t in bc.tasks(split)]
    assert len({bc._digest(p) for p in paths}) == len(paths)
    observed = [ep["task"] for ep in episodes["episodes"]]
    assert observed == list(bc.tasks("train"))
    changed = copy.deepcopy(episodes)
    changed["episodes"][0]["task"] = next(bc.tasks("held_out"))
    with pytest.raises(ValueError, match="digest"):
        bc.fit(changed)
    changed.pop("content_sha256")
    with pytest.raises(ValueError, match="training-only"):
        bc.fit(bc.seal(changed))


def test_frozen_weights_and_paired_replay():
    data = archived(bc.TRAIN)
    checkpoint = bc.fit(data)
    assert checkpoint == archived(bc.CHECKPOINT)
    w = np.array(checkpoint["weights"])
    assert w.shape == (3,3) and not np.array_equal(w,np.eye(3))
    report = bc.evaluate(checkpoint, data)
    expected = archived("embodiment-behavior-clone-evaluation-v1.json")
    # Kinematic solvers may round differently across math libraries.
    assert len(report["rows"]) == len({r["pair_id"] for r in report["rows"]}) == 8
    for row, ref in zip(report["rows"], expected["rows"], strict=True):
        assert row["pair_id"] == ref["pair_id"]
        for policy in ("teacher","learned"):
            replay = row[policy]
            assert replay["success"] == ref[policy]["success"] == all(s["passes"] for s in replay["samples"])
            assert replay["goal_rms_m"] == pytest.approx(ref[policy]["goal_rms_m"], abs=1e-10)
    changed = dict(checkpoint, weights=np.eye(3).tolist())
    changed.pop("content_sha256")
    with pytest.raises(ValueError, match="frozen"):
        bc.evaluate(bc.seal(changed), data)
