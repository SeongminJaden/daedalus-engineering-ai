import json
import math
import pytest
from projects.manipulator import embodiment_arch_shelf_limits as limits


def test_reproduce_and_boundary():
    root=limits.comparison.paired.middle.prior.previous.adapter.ROOT
    data=json.loads((root/"embodiment-arch-shelf-limits-v1.json").read_text())
    assert limits.study()==data
    assert [r["sampled_status"] for r in data["tasks"]]==["fail","unassessed","fail"]
    good=data["tasks"][1]
    s=good["root_stress_pa"]["demand"]
    b=good["tip_deflection_m"]["demand"]
    assert limits.study(s,b)["tasks"][1]["sampled_status"]=="pass"
    assert limits.study(s,math.nextafter(b,0))["tasks"][1]["sampled_status"]=="fail"


def test_clipping_failure_and_inconsistent_witness():
    load=limits.comparison.paired.middle.prior.base.retime.policy.segments.load
    task=load(*limits.SOURCE)["tasks"][1]
    clipped=dict(task,peak_requested_nm=10.1,clipped_commands=1)
    assert limits.screen(clipped,10)["sampled_status"]=="fail"
    with pytest.raises(ValueError,match="disagree"):
        limits.screen(dict(clipped,clipped_commands=0),10)
    missing=dict(task,peaks={})
    assert limits.screen(missing,10,1.,1.)["sampled_status"]=="unassessed"


@pytest.mark.parametrize("value",[float("nan"),float("inf"),-1,True])
def test_invalid_budgets(value):
    with pytest.raises(ValueError):
        limits.study(value,None)
