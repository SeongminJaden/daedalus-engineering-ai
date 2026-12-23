import math
import numpy as np
from projects.manipulator import embodiment_clone_increment_transfer as transfer


def test_sequential_inference_and_checkpoint_identity():
    report = transfer.study()
    assert len(report["pairs"]) == 4
    weights = np.array(report["contract"]["weights"])
    for pair in report["pairs"]:
        steps = pair["steps"]
        assert len(steps) == 3
        for i, row in enumerate(steps):
            req = row["request"]
            action = (np.array(req["goal_xyz"])-req["tool_xyz"]) @ weights
            np.testing.assert_allclose(row["increment"]["action_m"], action, atol=1e-14, rtol=0)
            assert row["response_sha256"] == transfer.clone.bc._digest(row["response"])
            if i:
                assert req["tool_xyz"] == steps[i-1]["achieved_m"]
                assert row["increment"]["q_before_rad"] == steps[i-1]["increment"]["q_after_rad"]
            assert np.linalg.norm(row["increment"]["delta_q_rad"]) <= .2+1e-14
            assert row["within_1mm"] == (math.dist(row["achieved_m"], req["goal_xyz"]) <= .001)


def test_paired_origins_retain_even_missed_sites():
    r = transfer.study()
    for origin in ((.45,.18,.02),(.475,.2,.04)):
        pair = [p for p in r["pairs"] if tuple(p["origin_m"]) == origin]
        assert {p["forearm_change_m"] for p in pair} == {-.02, 0.}
        assert len({p["task_id"] for p in pair}) == 1
        assert all([s["site"] for s in p["steps"]] == [1,2,3] for p in pair)
