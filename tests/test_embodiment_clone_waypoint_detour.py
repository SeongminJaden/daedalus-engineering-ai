import numpy as np
from projects.manipulator import embodiment_clone_waypoint_detour as m


def test_edited_site_only_and_shared_prefix():
    report = m.study()
    old = m.prior.load(*m.SOURCE)
    for p, b in zip(report["pairs"], old["pairs"]):
        prefix, mid, end = b["steps"]
        changed, rejoin = p["steps"]
        assert p["prefix_sha256"] == m.prior.clone.bc._digest(prefix)
        assert changed["increment"]["q_before_rad"] == prefix["increment"]["q_after_rad"]
        assert changed["request"]["tool_xyz"] == mid["request"]["tool_xyz"]
        np.testing.assert_allclose(np.subtract(changed["request"]["goal_xyz"],mid["request"]["goal_xyz"]), m.OFFSET_M)
        assert rejoin["request"]["goal_xyz"] == end["request"]["goal_xyz"]
        assert rejoin["request"]["tool_xyz"] == changed["achieved_m"]
        assert rejoin["increment"]["q_before_rad"] == changed["increment"]["q_after_rad"]


def test_ik_screen_separate_from_single_step_criteria():
    rows = [s for p in m.study()["pairs"] for s in p["steps"]]
    assert len(rows) == 8
    for s in rows:
        assert s["direct_goal_ik"]["position_status"] == "reached"
        assert s["within_1mm"] == (s["goal_error_m"] <= .001)
        assert s["increment"]["action_m"] == s["response"]["tool_delta_xyz_m"]
