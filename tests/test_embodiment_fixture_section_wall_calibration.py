import json
from projects.manipulator import embodiment_fixture_section_wall_calibration as s
from projects.manipulator import embodiment_fixture_section_ramp_wall as wall


def test_calibration_uses_actual_dims_only_for_requested_comparison(monkeypatch):
    monkeypatch.setattr(wall,"run_case",lambda updates,**kwargs:(updates,kwargs["dims"],kwargs["controller_dims"]))
    for thickness in (5.9,6.1):
        actual=(80,100,thickness)
        assert s.calibrated(thickness)["outcome"]==(4,actual,actual)
        assert wall.measure(thickness)["outcome"]==(4,actual,(80,100,6))


def test_control_provenance_and_calibration_geometry():
    data=json.loads((s.ref.ROOT/"embodiment-fixture-section-wall-calibration-v1.json").read_bytes())
    old=s.ref.frozen("embodiment-fixture-section-ramp-wall-v1.json",s.WALL_SHA)
    for c in data["cases"]:
        prior,=(r for r in old["cases"] if r["plant_section_mm"]==c["plant_section_mm"])
        assert c["fixed"]==s.summarize(prior)
        assert c["calibrated_controller_section_mm"]==c["plant_section_mm"]
        assert c["mass_kg"]==prior["outcome"]["structure"]["mass_kg"]
        for key in ("fixed","calibrated"):
            r=c[key]
            assert r["sample_count"]==768 and r["status"]=="completed"
            assert r["displacement_passes"]==(r["required_stiffness_nm_rad"]<=data["support_nm_rad"])
