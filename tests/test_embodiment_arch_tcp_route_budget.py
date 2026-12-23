import json

from projects.manipulator import embodiment_arch_tcp_route_budget as route


def test_exact_archive_and_carried_state():
    saved = json.loads((route.local.base.fixed.bc.ROOT / "embodiment-arch-tcp-route-budget-v1.json").read_text())
    assert route.study() == saved
    for mode, calls in (("fixed_first_setpoint",16),("fresh_inference",43)):
        rows = [r for r in saved["rows"] if r["mode"] == mode]
        assert len(rows) == 4 and sum(r["policy_calls"] for r in rows) == calls
        assert sum(r["updates"] for r in rows) == 43
        for row in rows:
            assert row["achieved_all"] and row["task"]["split"] == "held_out"
            assert [s["goal_m"] for s in row["sites"]] == row["task"]["xyz_m"]
            for left,right in zip(row["sites"], row["sites"][1:]):
                assert right["seed_rad"] == left["trial"]["updates"][-1]["q_after_rad"]


def test_budget_exhaustion_stops_sequence():
    fixed = route.local.base.fixed
    src = fixed.load(*route.local.diagnostic.SOURCE)
    row = src["rows"][0]
    arm = fixed.bc._changed_forearm_length(fixed.bc.build_arm(), row["forearm_change_m"])
    arm.tool_offset_m += src["extension_local_x_m"]
    sites = route.follow(arm,row["task"]["xyz_m"],src["seed_rad"],"fresh_inference",src,1)
    assert [s["status"] for s in sites] == ["timeout"] + ["unattempted_after_timeout"] * 3
    assert len(sites[0]["trial"]["updates"]) == 1
    assert all(s["trial"] is None and s["seed_rad"] is None for s in sites[1:])
