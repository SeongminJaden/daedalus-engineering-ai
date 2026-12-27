import pytest
from projects.manipulator import embodiment_frame_weigh_pan as study


def test_preregistered_geometry_and_exclusion_stops_inference(monkeypatch):
    def forbidden(*args,**kwargs):
        raise AssertionError("An excluded fixture must not query a policy or run the plant")
    monkeypatch.setattr(study.fixture.prior.s,"admission",
                        lambda *args:dict(admitted=True,historical_goal_gap_m=.0199))
    monkeypatch.setattr(study.prior.curriculum.adapter,"predict",forbidden)
    monkeypatch.setattr(study.seq.selection.timing,"movement",forbidden)
    doc=study.report()
    reg=doc["registration"]
    assert reg["geometry"]["goal_m"]==[.390,.265,.130] and reg["ticks"]==32
    assert study.io.digest(reg)==doc["registration_sha256"]
    assert not doc["gate"]["admitted"] and doc["run"] is None
    assert all(d["status"]=="excluded" for d in doc["decisions"].values())


def test_corrupt_qualified_velocity_rejected(monkeypatch):
    pinned=study.io.pinned
    def altered(ref):
        doc=pinned(ref)
        if ref==study.SETTLED:
            doc["qualified_end"]["qd_rad_s"][0]+=.001
        return doc
    monkeypatch.setattr(study.io,"pinned",altered)
    with pytest.raises(ValueError,match="predecessor"):
        study.report()
