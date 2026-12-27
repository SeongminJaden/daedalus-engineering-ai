from projects.manipulator import embodiment_frame_carton_rim as study


def test_fixed_geometry_and_lineage():
    data = study.report()
    reg = data["registration"]
    assert study.prior.io.digest(reg) == data["registration_sha256"]
    assert reg["geometry"]["goal_m"] == [.445, .235, .108]
    assert study.BUSBAR[1] == reg["sources"][study.BUSBAR[0]]
    assert len(set(reg["designs"].values())) == 2
    assert data["rows"]["nominal"]["tool_m"] != data["rows"]["short"]["tool_m"]
    for case in data["rows"].values():
        assert case["admission"]["admitted"]
        assert case["admission"]["historical_goal_gap_m"] >= .020
        for decision in case["decisions"].values():
            assert decision == dict(status="abstained", command_m=None, endpoint=None, dynamic=None)


def test_excluded_never_queries_policy_and_abstention_never_runs_ik():
    def unexpected(*args):
        raise AssertionError("Unexpected downstream call")
    result = study.evaluate({"admitted":False}, unexpected, unexpected)
    assert all(v["status"]=="excluded" for v in result.values())
    result = study.evaluate({"admitted":True}, lambda:dict(hull=None,radial=None), unexpected)
    assert all(v["status"]=="abstained" for v in result.values())


def test_identical_issued_commands_share_one_assessment():
    calls = []
    def assess(cmd):
        calls.append(cmd)
        return dict(status="static_fail")
    rows = study.evaluate({"admitted":True}, lambda:dict(hull=[1,2,3], radial=[1,2,3]), assess)
    assert len(calls)==1 and all(r["status"]=="static_fail" for r in rows.values())
