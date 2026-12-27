import pytest
from projects.manipulator import embodiment_frame_drain_collar_transfer as study


def test_geometry_and_historical_clearance_before_policy(monkeypatch):
    def forbidden(*args):
        raise AssertionError("Excluded fixture cannot query policy")
    monkeypatch.setattr(study.cube.adapter,"predict",forbidden)
    monkeypatch.setattr(study.cube.pan.fixture.prior.s,"admission",lambda *args:dict(admitted=True,historical_goal_gap_m=.019))
    doc=study.report()
    assert doc["registration"]["geometry"]["goal_m"]==[.375,.110,.145]
    assert doc["status"]=="excluded" and doc["actions"] is None and doc["run"] is None
    assert doc["registration_sha256"]==study.io.digest(doc["registration"])


def test_changed_achieved_velocity_blocks_experiment(monkeypatch):
    pinned=study.io.pinned
    def altered(ref):
        doc=pinned(ref)
        if ref==study.RELEASE:
            doc["release"]["qd_rad_s"][0]+=.001
        return doc
    monkeypatch.setattr(study.io,"pinned",altered)
    with pytest.raises(ValueError,match="loaded release"):
        study.report()
