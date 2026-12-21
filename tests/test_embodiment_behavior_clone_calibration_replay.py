import json
import pytest

from projects.manipulator import embodiment_behavior_clone_calibration_replay as m


def test_signed_noise_and_physical_mass_inversion():
    fit=m.fb.dynamics.load(m.FIT,m.FIT_SHA)
    _,_,_,_,_,plant,_=m.matched.inputs()
    link=plant.link("forearm")
    mass=link.mass_kg(2700.)
    gain=fit["two_hold"]["mass_error_gain_kg_per_nm"]
    for sign in (-1,0,1):
        est=m.fit_noise(fit,[sign*m.EPS,-sign*m.EPS])
        assert est["mass_kg"]==pytest.approx(mass+sign*m.EPS*gain)
        t=m.equivalent_wall_m(est["mass_kg"],link.length_m,.05,.07,2700.)
        assert 2700*link.length_m*(.05*.07-(.05-2*t)*(.07-2*t))==pytest.approx(est["mass_kg"])
    with pytest.raises(ValueError):
        m.equivalent_wall_m(3,1,1,1,1)


def test_archive_preserves_failures_and_control():
    doc=json.loads((m.fb.bc.ROOT/"embodiment-behavior-clone-calibration-replay-v1.json").read_text())
    m.fb.bc.verify(doc)
    control=m.fb.dynamics.load(m.CONTROL,m.CONTROL_SHA)
    assert doc["clean_runs"]==control["cases"]["learned"]["runs"]
    assert doc["trajectory_sha256"]==control["source_trajectory_sha256"]["learned"]
    for row in doc["comparisons"]:
        case=doc["cases"][row["case"]]
        assert case["controller_sha256"]!=doc["plant_sha256"]
        for i,r in enumerate(row["rates"]):
            a=doc["clean_runs"][i]
            b=case["runs"][i]
            assert b["plant_dt_s"]==a["plant_dt_s"]==1/r["plant_hz"]
            assert b["passes"]==all(r["checks"].values())
            for k,v in r["minus_clean"].items():
                assert v==b[k]-a[k]
