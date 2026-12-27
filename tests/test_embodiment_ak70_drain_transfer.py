from copy import deepcopy
import pytest
from projects.manipulator import embodiment_ak70_drain_transfer as study


def test_registered_fixture_and_predecessor():
    archive,fixture=map(study.enc.io.pinned,(study.AK70,study.DRAIN))
    release=study.release(archive)
    hold=archive["commissioning"]["hold"]["run"]["trace"][-1]
    assert release=={k:hold[k] for k in release}
    assert release["q_rad"]!=archive["run"]["trace"][-1]["q_rad"]
    assert archive["plan"]["goal_m"]!=fixture["registration"]["geometry"]["goal_m"]
    assert archive["plan"]["policy_sha256"]==fixture["registration"]["model_sha256"]


@pytest.mark.parametrize("change",["borrowed_velocity","borrowed_goal_trajectory","mixed_load"])
def test_fail_closed_on_wrong_start(change):
    doc=deepcopy(study.enc.io.pinned(study.AK70))
    if change=="borrowed_velocity":
        doc["release"]["qd_rad_s"][0]+=.0001
    elif change=="borrowed_goal_trajectory":
        doc["release"]["q_rad"]=doc["run"]["trace"][-1]["q_rad"]
    else:
        doc["plan"]["payload_kg"]=.150
        doc["plan_sha256"]=study.enc.io.digest(doc["plan"])
    with pytest.raises(ValueError):
        study.release(doc)
