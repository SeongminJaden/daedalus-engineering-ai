import json

import numpy as np
import pytest
from projects.manipulator import embodiment_shelf_clone_training as study


def test_exact_archive_and_no_shelf_command():
    r = study.audit()
    assert (json.dumps(r, indent=2, sort_keys=True, allow_nan=False)+"\n").encode() == study.ARCHIVE.read_bytes()
    assert r["baseline"]["clone_response"] is r["augmented"]["command_target_xyz_m"] is None
    assert r["policy_execution"] is None and r["remaining_sites_queried"] == 0
    for k in ("baseline", "augmented"):
        assert r[k]["max_signed_facet_distance_m"] > r[k]["tolerance_m"]
    assert r["training_domain_control"]["augmented"]["status"] == "issued"
    assert r["training_domain_control"]["baseline"]["status"] == "abstained_outside_hull"


def test_fit_cannot_read_shelf_and_matches_independent_ridge(monkeypatch):
    reader = study.bundle.pinned
    def train_only(path, digest):
        assert path in (study.gate.data / study.bc.TRAIN, study.bundle.DEFAULT)
        return reader(path, digest)
    monkeypatch.setattr(study.bundle, "pinned", train_only)
    model, rows = study.fit_train_only()
    assert (model["original_count"], model["extra_count"]) == (12,8)
    x = np.array([np.subtract(r["goal_xyz"],r["tool_xyz"]) for r in rows])
    y = np.array([r["action_m"] for r in rows])
    w, *_ = np.linalg.lstsq(np.vstack([x,np.sqrt(study.bc.RIDGE)*np.eye(3)]),
                             np.vstack([y,np.zeros((3,3))]),rcond=None)
    np.testing.assert_allclose(model["weights"],w,atol=5.1e-13,rtol=0)


def test_modified_training_pose_is_rejected(monkeypatch):
    poses = list(study.lessons.TRAIN_POSES)
    poses[0] = tuple(q+0.01 for q in poses[0])
    monkeypatch.setattr(study.lessons, "TRAIN_POSES", poses)
    with pytest.raises(ValueError, match="training lessons changed"):
        study.fit_train_only()
