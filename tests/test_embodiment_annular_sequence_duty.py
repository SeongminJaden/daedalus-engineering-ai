import math

import pytest

from projects.manipulator import embodiment_annular_sequence_duty as study


def test_cumulative_rms_uses_applied_torque_and_keeps_requested_peak():
    def run(levels):
        commands=[dict(applied_nm=[x]*6, requested_nm=[2*x]*6) for x in levels]
        return dict(trace_sha256="test",trace=[dict(command=c) for c in commands+[None]])
    summary=study.summarize([run([1]),run([-3,-3,-3])],[3]*6)
    axis=summary["axes"][0]
    assert axis["rms_nm"] == pytest.approx(math.sqrt(7))
    assert axis["peak_abs_applied_nm"] == 3 and axis["peak_abs_requested_nm"] == 6
    assert summary["duration_s"] == 4/32


@pytest.mark.parametrize("tamper", ["start", "goal", "trace"])
def test_rejects_discontinuity_or_nonidentical_reference(tamper):
    arm="145.462_mm"
    first,ret,second=[study.io.read(study.io.ROOT,*s)["cases"][arm]
                      for s in (study.ARC,study.prior.RETURN,study.SECOND)]
    if tamper=="start":
        second["start"]=first["start"]
    elif tamper=="goal":
        second["segments"][0]["goal_m"][2]+=.01
    else:
        second["segments"][0]["run"]["trace"][0]["command"]["applied_nm"][0]+=.01
    with pytest.raises(ValueError):
        study.chain(first,ret,second)


def test_trace_reuse_only_for_counterfactual():
    for row in study.report()["cases"].values():
        actual,reset=row["observed"],row["reset_counterfactual"]
        assert actual["duration_s"]==reset["duration_s"]==6
        assert len(set(actual["trace_ids"]))==9
        assert reset["trace_ids"][:4]==reset["trace_ids"][-4:]
        assert actual["trace_ids"][:5]==reset["trace_ids"][:5]
        assert actual["failed_original"]==actual["failed_tighter"]==reset["failed_original"]==[2]
