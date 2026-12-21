import json

import numpy as np
import pytest

from projects.manipulator import embodiment_behavior_clone_timing as m


def test_scaled_torque_matches_full_direct_and_keeps_witness():
    src=m.dynamics.load(m.dynamics.SOURCE,m.dynamics.SOURCE_SHA)
    pair=src["pairs"][0]
    arm=m.bc._changed_forearm_length(m.bc.build_arm(),pair["forearm_change_m"])
    q=np.array([k["q_rad"] for k in pair["policies"]["learned"]["knots"]])
    fn=m.sample_path(arm,q)
    for dt in (.25,.0625):
        result=fn(dt,4)
        direct=[]
        for s in range(3):
            for j in range(int(s!=0),5):
                state=m.dynamics.quintic(q[s],q[s+1],j/4,dt)
                direct.append(m.dynamics.inverse_dynamics(arm,*state,2700.))
        direct=np.array(direct)
        assert result["samples"]==13
        assert result["margin_nm"]==pytest.approx(10-abs(direct).max(),abs=1e-10)
        assert result["over_limit_sample_count"]==int((abs(direct)>10).any(axis=1).sum())


def test_archive_coverage_joins_and_dense_grid():
    report=json.loads((m.bc.ROOT/"embodiment-behavior-clone-timing-v1.json").read_text())
    m.bc.verify(report)
    assert len({r["trajectory_sha256"] for r in report["rows"]})==8
    first=next((s["duration_per_move_s"] for s in report["summary"] if s["torque_failures"]),None)
    assert first==report["first_sampled_failure_duration_s"]
    target=first if first is not None else min(m.DURATIONS)
    for row in report["rows"]:
        coarse=next(r for r in row["durations"] if r["duration_per_move_s"]==target)
        fine=row["density_check"]
        assert coarse["samples"]==73 and fine["samples"]==145
        assert fine["margin_nm"] <= coarse["margin_nm"] + 1e-12
        for case in row["durations"]:
            scale=.5/case["duration_per_move_s"]
            assert case["peak_speed_rad_s"]==pytest.approx(row["durations"][0]["peak_speed_rad_s"]*scale)
            assert case["peak_acceleration_rad_s2"]==pytest.approx(row["durations"][0]["peak_acceleration_rad_s2"]*scale**2)
