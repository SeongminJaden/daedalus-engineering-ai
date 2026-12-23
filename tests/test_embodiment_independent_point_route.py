import json
from pathlib import Path
import numpy as np
from projects.manipulator import embodiment_independent_point_route as m


def test_archive_identity_carry_and_negative_control():
    study = m.study()
    archive = Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-independent-point-route-v1.json"
    assert json.loads(json.dumps(study)) == json.loads(archive.read_text())
    for c in study["cases"]:
        rows = c["rows"]
        assert c["accepted_count"] == 3
        assert c["excluded_control"]["position_status"] == "outside_reach_bound"
        assert c["excluded_control"]["target_id"] not in study["ordered_target_ids"]
        assert rows[0]["sequential"]["proposed_q_rad"] == rows[0]["independent_q_rad"]
        for i,r in enumerate(rows):
            s = r["sequential"]
            prev = rows[i-1]["sequential"]["proposed_q_rad"] if i else c["route_start_q_rad"]
            assert s["seed_q_rad"] == prev and s["position_jacobian_rank"] == 3
            np.testing.assert_allclose(np.subtract(s["proposed_q_rad"],prev),s["delta_q_rad"])


def test_failure_blocks_suffix(monkeypatch):
    solve = m.design.prior.clone.bc.solve_position
    def reject(arm,p,*args):
        result = solve(arm,p,*args)
        if tuple(p)==m.ROUTE[1]:
            result["position_status"] = "iteration_limit"
        return result
    monkeypatch.setattr(m.design.prior.clone.bc,"solve_position",reject)
    for c in m.study()["cases"]:
        assert [r["status"] for r in c["rows"]] == ["accepted","failed","not_attempted_after_failed_waypoint"]
        assert c["rows"][-1]["sequential"] is None
