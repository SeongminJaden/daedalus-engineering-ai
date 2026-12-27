from copy import deepcopy

import pytest
from projects.manipulator import embodiment_encoder_deep_retime as study


@pytest.fixture(scope="module")
def archived():
    return study.prior.enc.io.pinned(study.CONTROL)


def test_release_and_original_deadline(archived):
    p,state,q = study.inputs(archived)
    assert p["clock_ticks"]==[64,16,64] and study.TICKS==80
    assert all(state[k]==v for k,v in archived["release"].items())
    assert q==archived["target_static"]["q_rad"]
    summary=study.summarize(archived["run"],archived["checks"])
    assert summary["status"]=="failed" and summary["duration_s"]==2
    assert summary["peak_requested_nm"]>p["caps"]["requested_torque_nm"]


@pytest.mark.parametrize("case",["velocity","command","joint_target"])
def test_forbidden_substitution(archived,case):
    source=deepcopy(archived)
    if case=="velocity":
        source["release"]["qd_rad_s"][0]+=.001
    elif case=="command":
        source["command_m"][0]+=.001
    else:
        source["ik"]["retarget_q_rad"][0]+=.001
    with pytest.raises(ValueError):
        study.inputs(source)
