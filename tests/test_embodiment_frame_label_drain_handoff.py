import pytest
from projects.manipulator import embodiment_frame_label_drain_handoff as study


def test_end_is_exact_and_substituted_velocity_rejected():
    label=study.io.pinned(study.drain.RELEASE)
    state=study.achieved(label)
    assert state!=label["release"]
    assert all(v==label["run"]["trace"][-1][k] for k,v in state.items())
    label["qualified_end"]["qd_rad_s"]=label["release"]["qd_rad_s"]
    with pytest.raises(ValueError,match="handoff"):
        study.achieved(label)


def test_failed_predecessor_never_releases():
    assert study.achieved(dict(status="failed")) is None


def test_exclusion_blocks_policy(monkeypatch):
    monkeypatch.setattr(study.cube.pan.fixture.prior.s,"admission",lambda *args:dict(admitted=True,historical_goal_gap_m=.001))
    def forbidden(*args):
        raise AssertionError("No policy query after exclusion")
    monkeypatch.setattr(study.cube.adapter,"predict",forbidden)
    doc=study.report()
    assert doc["status"]=="excluded" and doc["run"] is None and doc["actions"] is None
    assert doc["registration"]["start_sha256"]!=doc["registration"]["original_release_sha256"]
