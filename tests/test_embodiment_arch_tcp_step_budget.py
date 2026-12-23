import json
import math

from projects.manipulator import embodiment_arch_tcp_step_budget as budget


def test_regeneration_and_exact_baseline():
    report = budget.study()
    saved = json.loads((budget.base.fixed.bc.ROOT / "embodiment-arch-tcp-step-budget-v1.json").read_text())
    assert report == saved
    parent = budget.base.fixed.load(*budget.SOURCE)
    source_sites = {(r["pair_id"], i): s for r in parent["rows"] for i, s in enumerate(r["sites"])}
    for row in report["rows"]:
        source = source_sites.pop((row["pair_id"], row["site"]))
        assert row["seed_rad"] == source["q_before_rad"] and row["goal_m"] == source["goal_m"]
        for mode in budget.MODES:
            assert row["cases"][1]["results"][mode] == source["cases"][mode]
    assert not source_sites


def test_fixed_protocol_and_timeout_witnesses():
    path = budget.base.fixed.bc.ROOT / "embodiment-arch-tcp-step-budget-v1.json"
    report = json.loads(path.read_text())
    for i, (cap, expected) in enumerate(zip((.1, .2, .3), (12, 16, 16), strict=True)):
        for mode in budget.MODES:
            passes = 0
            for row in report["rows"]:
                case = row["cases"][i]
                trial = case["results"][mode]
                updates = trial["updates"]
                passes += trial["passed"]
                assert case["cap_rad"] == cap
                assert updates[0]["response"] == row["cases"][1]["results"][mode]["updates"][0]["response"]
                assert sum(s["response"] is not None for s in updates) == (1 if mode == "fixed_first_setpoint" else len(updates))
                assert all(s["joint_step_norm_rad"] <= cap + 1e-12 for s in updates)
                assert all(s["error_m"] > .001 for s in updates[:-1])
                assert trial["passed"] == (math.dist(updates[-1]["achieved_m"], row["goal_m"]) <= .001)
                assert trial["passed"] or len(updates) == 12
            assert passes == expected
