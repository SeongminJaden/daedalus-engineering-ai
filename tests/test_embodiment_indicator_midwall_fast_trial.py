import pytest


def test_peak_witness_and_withheld_execution(monkeypatch):
    from projects.manipulator import embodiment_indicator_midwall_fast_trial as study
    def forbidden(*args,**kwargs):
        pytest.fail("Withheld trial entered the plant")
    monkeypatch.setattr(study.cap.loaded,"movement",forbidden)
    r=study.audit()
    p,f=r["protocol"],r["forecast"]
    assert p["ticks"]==48 and p["control_ticks"]==64
    assert r["protocol_sha256"]==study.io.digest(p)
    peak=max(f["samples"],key=lambda x:x["stress_pa"])
    assert len(f["samples"])==49 and peak["time_s"]==39/32
    assert peak["stress_pa"]==pytest.approx(92717.32931545)
    assert p["caps"]["stress_pa"]-peak["stress_pa"]==f["margins"]["stress_pa"]
    assert f["margins"]["torque_nm"]>0 and f["margins"]["displacement_m"]>0
    assert r["status"]=="forecast_withheld" and r["run"] is None
    assert r["assessment"]["passed"] is None and r["control"]["passed"] is True


def test_substituted_release_rejected(monkeypatch):
    from projects.manipulator import embodiment_indicator_midwall_fast_trial as study
    original=study.cap.verify_release
    monkeypatch.setattr(study.cap,"verify_release",lambda d:dict(original(d),qd_rad_s=[0.]*6))
    with pytest.raises(ValueError,match="commissioning release"):
        study.audit()
