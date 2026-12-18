import json

import numpy as np
import pytest

from projects.manipulator import embodiment_fixture_load as pilot


def test_integrity_and_unassessed():
    with pytest.raises(ValueError,match="digest"):
        pilot.load_paths(b"{}")
    row = dict(role="baseline",design_sha256="stub",kinematics=dict(status="failed",failed_waypoints=[7]))
    assert pilot.measure(None,row,None,None)["failed_waypoints"] == [7]


def test_measurement_sites_and_independent_signed_replay(monkeypatch):
    spec = pilot.load_spec((pilot.ROOT/"embodiment-task-family-v1.json").read_bytes())
    path = pilot.load_paths((pilot.ROOT/"embodiment-fixture-ik-v1.json").read_bytes())["tasks"][0]
    design = path["designs"][0]
    task = next(t for t in spec["tasks"] if t["task_id"] == path["task_id"])
    ends = [(k,task[k]["position_m"],task[k]["extrinsic_xyz_deg"]) for k in ("start","finish")]
    ref = pilot.waypoints(*ends,96)
    arm = next(arm for role,_,arm in pilot.frozen_arms() if role == design["role"])
    real_samples = pilot.segment_samples
    seen = {}
    def observe(*args):
        for site in real_samples(*args):
            seen[site[:2]] = site[2:]
            yield site
    monkeypatch.setattr(pilot,"segment_samples",observe)
    result = pilot.measure(arm,design,ref,spec)
    assert len(seen) == result["site_count"] == 108
    for i in range(11):
        left,right = seen[i,8],seen[i+1,0]
        np.testing.assert_allclose(left[0],right[0],atol=1e-12)
        assert not np.allclose(left[2],right[2])
    assert result["sampled_error_maxima"]["position_error_m"]["side"] == "interior"
    for screen in result["load_screens"]:
        witness = min(screen["joints"],key=lambda w:w["margin_nm"])
        q,v,a = seen[witness["segment"],witness["subdivision"]]
        inertia,g,c = pilot.point_terms(arm,q,v,screen["payload_kg"],[.04,.02,0.])
        torque = pilot.inverse_dynamics(arm,q,v,a,2700.) + inertia @ a + g + c
        axis = [j.name for j in arm.actuated_joints()].index(witness["joint"])
        assert torque[axis] == pytest.approx(witness["signed_torque_nm"])
    archive = json.loads((pilot.ROOT/"embodiment-fixture-load-v1.json").read_text())
    assert [t["task_id"] for t in archive["tasks"]] == list(pilot.DEVELOPMENT_IDS)
    stored = archive["tasks"][0]["designs"][0]
    assert [s["passes"] for s in stored["load_screens"]] == [s["passes"] for s in result["load_screens"]]
