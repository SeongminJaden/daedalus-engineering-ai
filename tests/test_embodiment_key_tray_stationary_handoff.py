from copy import deepcopy

import pytest

from projects.manipulator import embodiment_key_tray_stationary_handoff as study


def test_source_guards_and_blocked_suffix():
    name, sha = study.frontier.SLOW["4.0"]
    record = study.frontier.data.dataset.pinned(study.frontier.data.dataset.ROOT/name, sha)
    source = deepcopy(record)
    source["legs"][-1]["run"]["trace"][-1]["q_rad"][0] += .01
    with pytest.raises(ValueError, match="trace"):
        study.endpoint(source)
    record["legs"][-1]["status"] = "failed"
    assert study.endpoint(record) is None


def test_settled_endpoint_cannot_hide_interior_velocity_failure():
    q = [0.0]*6
    state = dict(q_rad=q, qd_rad_s=q, reference_q_rad=q)
    rows = [dict(**state,tick=i,error_m=0.) for i in range(9)]
    rows[2]["qd_rad_s"] = [.11]+q[1:]
    run = dict(trace=rows,checks={"terminal_speed":True},trace_sha256="test",peak_requested_nm=1.,stress_pa=1.,
               min_gap_mm=1.,displacement_m=0.,clipped_commands=0,stop=None,stock_sha256="stock")
    protocol = dict(limits={"goal_limit_m":.001},joint_endpoint_limit_rad=.01,terminal_speed_limit_rad_s=.1)
    limits = dict(requested_nm=4.,stress_pa=95000.)
    result = study.assess(run,state,protocol,limits)
    assert not result["passed"]
    assert result["witnesses"]["speed_rad_s"]["tick"] == 2
    rows[0]["qd_rad_s"] = [.01]+q[1:]
    with pytest.raises(ValueError, match="achieved"):
        study.assess(run,state,protocol,limits)


def test_replay_byte_parity_and_independent_speed_witnesses():
    from hashlib import sha256
    result = study.audit()
    encoded = study.frontier.data.dataset.prior.encoded(result).encode()
    assert sha256(encoded).hexdigest() == "e938bee43af708031305a876b3652f1528235680e12ac9e4666283024764cb71"
    for case in result["cases"].values():
        h = case["hold"]
        assert case["status"] == "passed" and len(h["trace"]) == 9
        assert max(abs(v) for r in h["trace"] for v in r["qd_rad_s"]) == h["witnesses"]["speed_rad_s"]["peak"]
        assert h["trace"][-1]["command"] is None
