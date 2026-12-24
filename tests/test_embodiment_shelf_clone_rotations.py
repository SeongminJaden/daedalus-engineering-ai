import json

import numpy as np
import pytest

from projects.manipulator import embodiment_shelf_clone_rotations as study


def test_proper_group_and_weighted_fit(monkeypatch):
    original = study.prior.bundle.pinned
    permitted = {study.prior.gate.data/study.prior.bc.TRAIN,study.prior.bundle.DEFAULT}
    def only_training(path, sha):
        assert path in permitted
        return original(path,sha)
    monkeypatch.setattr(study.prior.bundle,"pinned",only_training)
    matrices = list(study.rotations())
    assert len(set(m.tobytes() for m in matrices)) == 24
    assert all(np.array_equal(m.T@m,np.eye(3)) and np.linalg.det(m)==1 for m in matrices)
    model,rows = study.fit_train_only()
    assert len(rows) == 204 and model["weighted_count"] == 20
    for i in range(20):
        assert sum(r["weight"] for r in rows if r["parent"]==i) == pytest.approx(1)
    x=np.array([r["dx"] for r in rows])
    y=np.array([r["action"] for r in rows])
    w=np.sqrt([r["weight"] for r in rows])[:,None]
    fit=np.linalg.lstsq(np.vstack([w*x,np.sqrt(model["ridge_m2"])*np.eye(3)]),
                        np.vstack([w*y,np.zeros((3,3))]),rcond=None)[0]
    np.testing.assert_allclose(model["weights"],fit,atol=5.1e-13,rtol=0)


def test_archive_command_and_negative_control():
    r=study.audit()
    assert (json.dumps(r,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()==study.ARCHIVE.read_bytes()
    assert r["rotated"]["status"]=="issued" and r["unrotated"]["status"]==r["baseline"]["status"]=="abstained_outside_hull"
    tool,goal = r["request"]["tool_xyz"],r["request"]["goal_xyz"]
    np.testing.assert_allclose(r["rotated"]["command_target_xyz_m"],
                               tool+np.subtract(goal,tool)@np.array(r["model"]["weights"]),atol=1e-15,rtol=0)
    assert r["out_of_domain"]["decision"]["command_target_xyz_m"] is None
    assert r["policy_execution"] is None and r["remaining_sites_queried"]==0


def test_overlapping_training_goal_refused(monkeypatch):
    model,rows=study.fit_train_only()
    archived=json.loads(study.ARCHIVE.read_bytes())
    rows[0]["goal"]=archived["request"]["goal_xyz"]
    monkeypatch.setattr(study,"fit_train_only",lambda:(model,rows))
    with pytest.raises(ValueError,match="matched a training lesson"):
        study.audit()
