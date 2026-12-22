import json
from pathlib import Path

import numpy as np
from scipy.integrate import quad_vec
from projects.manipulator import embodiment_cartesian_position_feedforward as study


def test_position_equivalent_acceleration_matches_time_weighted_reference_integral():
    knots = np.array([[0,.2],[.6,-.8],[-.4,.1]])
    dt = .103
    def ref(t):
        i = min(int(t/dt),1)
        return study.base.retime.policy.segments.quintic(knots[i],knots[i+1],(t-i*dt)/dt,dt)
    for start,end in [(0,.025),(.1,.125),(.2,2*dt)]:
        qr,vr,_ = ref(start)
        acceleration = study.position_acceleration(knots,dt,start,end,vr)
        h = end-start
        integral,_ = quad_vec(lambda t:(end-t)*ref(t)[2],start,end,points=[dt] if start<dt<end else [])
        np.testing.assert_allclose(.5*h*h*acceleration,integral,atol=1e-12)
        np.testing.assert_allclose(qr+h*vr+.5*h*h*acceleration,ref(end)[0],atol=1e-12)


def test_three_way_paired_clock_and_reference_lineage():
    path = Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-cartesian-position-feedforward-v1.json"
    report = json.loads(path.read_bytes())
    prev = study.base.retime.policy.segments.load(*study.SOURCE)
    assert len(report["cases"]) == 4
    for case,past in zip(report["cases"],prev["cases"],strict=True):
        assert case["reference_sha256"] == past["reference_sha256"] and case["segment_s"] == past["segment_s"]
        for new,old in zip(case["pairs"],past["pairs"],strict=True):
            run = new["position_run"]
            vel = old["average_acceleration_run"]
            assert new["velocity_run_sha256"] == study.base.retime.policy.learned.bc._digest(vel)
            assert new["instantaneous_sites"] == old["baseline_sites"]
            assert run["sites"][0] == vel["sites"][0]
            assert [c["time_s"] for c in run["commands"]] == [c["time_s"] for c in vel["commands"]]
            assert [s["time_s"] for s in run["sites"]] == [s["time_s"] for s in vel["sites"]]
            assert run["clipped_commands"] == 0 and run["failure"] is None
            assert run["passes_all"] == (case["forearm_delta_m"]<0 or case["policy"]=="clone")


def test_long_teacher_failure_reproduces_at_original_clock():
    import pytest
    path = Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-cartesian-position-feedforward-v1.json"
    case, = (c for c in json.loads(path.read_bytes())["cases"] if c["policy"]=="teacher" and c["forearm_delta_m"]>0)
    parent = study.base.retime.policy.segments.load(*study.base.retime.SOURCE)
    route, = (r for r in parent["records"] if r["record_id"]==case["record_id"])
    bc = study.base.retime.policy.learned.bc
    arm = bc._changed_forearm_length(bc.build_arm(),case["forearm_delta_m"])
    run = study.base.replay(arm,route["policies"]["teacher"],case["segment_s"],400,
                            hold_acceleration=study.position_acceleration)
    assert [s["passes"] for s in run["sites"]] == [True,False,True]
    assert [s["error_m"] for s in run["sites"]] == pytest.approx(
        [s["error_m"] for s in case["pairs"][0]["position_run"]["sites"]],abs=1e-12)
