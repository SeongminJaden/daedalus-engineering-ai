import json
import math

from projects.manipulator import embodiment_arch_tcp_action_diagnostic as diagnostic


def test_archive_regenerates_and_preserves_all_failures():
    saved = json.loads((diagnostic.parent.fixed.bc.ROOT / "embodiment-arch-tcp-action-diagnostic-v1.json").read_text())
    assert diagnostic.study() == saved
    sites = [s for row in saved["rows"] for s in row["sites"]]
    assert len(sites) == 16
    for site in sites:
        assert site["archived_error_m"] > .001
        assert site["commanded_setpoint_goal_distance_m"] < .001
        cases = site["cases"]
        assert not cases["exact_displacement_once"]["passed"]
        assert cases["fixed_first_setpoint"]["passed"] and cases["fresh_inference"]["passed"]
        assert cases["fixed_first_setpoint"]["updates"][0] == cases["fresh_inference"]["updates"][0]


def test_matched_budget_and_fixed_command_semantics():
    for row in diagnostic.study()["rows"]:
        for site in row["sites"]:
            fixed = site["cases"]["fixed_first_setpoint"]["updates"]
            fresh = site["cases"]["fresh_inference"]["updates"]
            assert all(s["response"] is not None for s in fresh)
            target = fixed[0]["response"]["command_target_xyz_m"]
            for previous, update in zip(fixed, fixed[1:]):
                assert update["response"] is None
                assert update["action_m"] == [a-b for a,b in zip(target, previous["achieved_m"])]
            for trial in (fixed, fresh):
                assert 1 < len(trial) <= diagnostic.MAX_STEPS
                assert all(s["error_m"] > .001 for s in trial[:-1])
                assert math.isclose(trial[0]["joint_step_norm_rad"], .2)
