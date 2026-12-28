import pytest
from projects.manipulator import embodiment_annular_opposite_ik as study


@pytest.mark.parametrize("issue,status", [("joint","ik_failed"),("gap","static_failed"),(None,"static_pass")])
def test_carry_failed_witness_and_blocked_suffix(issue,status):
    calls = []
    def solve(goal, seed):
        calls.append(seed)
        return dict(retarget_q_rad=[goal], position_status="reached",
                    within_joint_limits=(issue!="joint" or goal!=2))
    def sample(q):
        return dict(joint_limits=True,stock_pass=(issue!="gap" or q[0]!=1.25))
    rows = study.sequence([1,2,3],dict(q_rad=[.2],reference_q_rad=[.1]),solve,sample)
    assert rows[0]["samples"][0]["q_rad"] == [.2]
    assert calls[:2] == [[.1],[1]]
    assert rows[1]["status"] == status
    if issue:
        assert rows[2]["status"] == "blocked_predecessor" and rows[2]["ik"] is None
        assert len(calls) == 2
    else:
        assert calls[-1] == [2]


def test_clearance_requires_unique_complete_strictly_positive_pairs():
    expected = {("a","b"),("a","c")}
    pairs = [dict(pair=k,distance_mm=0.1,status="positive_gap") for k in sorted(expected)]
    assert study.clearance(pairs,expected)
    assert not study.clearance(pairs[:1]*2,expected)
    pairs[0]["distance_mm"] = 0
    assert not study.clearance(pairs,expected)


def test_registered_arm_and_stock_audit():
    report = study.report()
    assert report["registration_sha256"] == study.SEAL
    assert report["all_static_pass"] and report["dynamic_outcome"] is None
    assert all(len(row["samples"]) == 5 for row in report["rows"])
    assert all(len(s["stock_pairs"]) == 10 for row in report["rows"] for s in row["samples"])
