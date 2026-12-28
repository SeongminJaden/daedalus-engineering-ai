import pytest

from projects.manipulator import embodiment_annular_reference_work as study


def sample(i, q, speed, torque):
    command = None if torque is None else {"applied_nm": [torque, -torque]+[0.]*4, "requested_nm": [99.]*6}
    return dict(tick=i, time_s=i/32, q_rad=[q,q]+[0.]*4, qd_rad_s=[speed,speed]+[0.]*4, command=command)


def test_signed_work_and_power_with_opposing_actuators():
    samples = [sample(0, 0, 0, 2), sample(1, .125, 8, -.5), sample(2, .25, 0, None)]
    m = study.summarize(samples, study.io.digest(samples))
    assert m["net_j"] == 0.
    assert m["positive_interval_j"] == m["absorbed_interval_j"] == .3125
    assert m["axes"][0]["net_j"] == .1875
    assert m["sampled_peak_abs_net_power_w"] == 0.
    assert m["sampled_peak_abs_single_joint_power_w"] == 16.


def test_bad_clock_or_terminal_command_rejected():
    rows = [sample(0, 0, 0, 1), sample(1, .125, 8, 0)]
    with pytest.raises(ValueError, match="terminal"):
        study.summarize(rows, study.io.digest(rows))
    rows[-1].update(command=None, time_s=.25)
    with pytest.raises(ValueError, match="sampling"):
        study.summarize(rows, study.io.digest(rows))


def test_reference_comparisons_use_four_segments_and_exclude_setup():
    d = study.report()
    assert len(d["unique_traces"]) == 16
    for arm, diff in d["segmented_minus_endpoint"].items():
        seg = d["task_movements"][arm+"/annular/segmented"]
        assert len(seg["traces"]) == 4
        assert seg["metrics"]["duration_s"] == 2.
        assert diff["duration_s"] == 0
        assert diff["sampled_peak_abs_single_joint_power_w"] > 0
