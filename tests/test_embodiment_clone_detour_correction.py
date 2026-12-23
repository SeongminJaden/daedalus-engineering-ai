from core.assembly import forward_kinematics
from projects.manipulator import embodiment_clone_detour_correction as m


def test_exact_one_step_and_immediate_stop_on_all_development_cases():
    rows = m.study()["pairs"]
    assert len(rows) == 4
    for row in rows:
        result = row["correction"]
        assert result["status"] == "within_tolerance" and len(result["updates"]) == 1
        assert result["initial_error_m"] > .001 >= result["final_error_m"]
        assert result["final_error_m"] == row["archived_final_error_m"]


def test_already_reached_and_unreachable_budget_controls():
    arm = m.prior.clone.bc.build_arm()
    seed = m.prior.clone.bc.SEED
    args = (m.prior.clone.contract()["protocol"]["action"], .01, .2)
    xyz = forward_kinematics(arm, seed).tool_position().tolist()
    assert m.correct(arm, seed, xyz, *args)["updates"] == []
    far = [10., 0., 0.]
    r = m.correct(arm, seed, far, *args)
    assert r["status"] == "budget_exhausted" and len(r["updates"]) == 4 and r["final_error_m"] > .001
    for old, new in zip(r["updates"], r["updates"][1:]):
        assert new["request"]["tool_xyz"] == old["achieved_m"]
        assert new["increment"]["q_before_rad"] == old["increment"]["q_after_rad"]
        assert new["request"]["goal_xyz"] == far
