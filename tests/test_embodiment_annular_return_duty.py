import math

import pytest

from projects.manipulator import embodiment_annular_return_duty as study


@pytest.mark.parametrize("change", ["velocity", "predecessor", "applied_torque"])
def test_changed_handoff_or_trace_rejected(change):
    doc = study.io.read(study.io.ROOT, *study.duty.work.SOURCE)
    arm = "125.462_mm"
    c = study.io.read(study.io.ROOT, *study.RETURN)["cases"][arm]
    ep = doc["episodes"][doc["option_episodes"][arm+"/segmented"]["annular"]]
    if change == "velocity":
        c["start"]["qd_rad_s"] = [0.]*6
    elif change == "predecessor":
        c["predecessor_trace_sha256"] = ep["task_traces"][0]
    else:
        c["run"]["trace"][0]["command"]["applied_nm"][0] += .001
    with pytest.raises(ValueError):
        study.task_moments(doc, ep, arm, c)


def test_duty_uses_single_return_and_arbor_gate_blocks_short_arm():
    d = study.report()
    for k,row in d["results"].items():
        a,i = row["arbor"],row["index_with_return"]
        assert (a["duration_s"], i["duration_s"]) == (2.,6.5)
        assert len(set(i["trace_ids"])) == len(i["trace_ids"]) == 7
        assert len(a["trace_ids"]) == 1
        assert row["half_count_mix"]["rms_nm"][1] == pytest.approx(
            math.sqrt((a["integral_nm2_s"][1]+i["integral_nm2_s"][1])/8.5))
        sizes = row["budgets"]["original"]["eligible_sizes"]
        tighter = row["budgets"]["tighter"]["eligible_sizes"]
        if k.startswith("125"):
            assert not sizes and not tighter
            assert min(row["required_multipliers"]) < .995
        else:
            assert len(sizes) == 25 and len(tighter) == 20
            assert set(tighter) <= set(sizes)
