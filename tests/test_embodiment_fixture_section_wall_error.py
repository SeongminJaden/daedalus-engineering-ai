import json
import pytest

from projects.manipulator import embodiment_fixture_section_wall_error as s
from projects.manipulator import embodiment_fixture_section_ramp_wall as wall


def test_error_changes_only_controller_geometry(monkeypatch):
    monkeypatch.setattr(wall,"run_case",lambda updates,**kw:(updates,kw["dims"],kw["controller_dims"]))
    for thickness in (5.88,5.92):
        assert s.simulate(thickness)["outcome"]==(4,(80,100,5.9),(80,100,thickness))
    with pytest.raises(ValueError,match="Conflicting"):
        wall.measure(5.9,matched_controller=True,controller_wall_mm=5.88)


def test_archived_controls_and_actual_plant():
    data=json.loads((s.ref.ROOT/"embodiment-fixture-section-wall-error-v1.json").read_bytes())
    old=s.ref.frozen("embodiment-fixture-section-wall-calibration-v1.json",s.CALIBRATION_SHA)
    base,=(r for r in old["cases"] if r["plant_section_mm"]==data["plant_section_mm"])
    assert data["mass_kg"]==base["mass_kg"] and data["principal_inertias_at_com_kg_m2"]==base["inertia_kg_m2"]
    assert data["exact_control"]["metrics"]==base["calibrated"] and data["nominal_control"]["metrics"]==base["fixed"]
    assert [r["controller_wall_mm"] for r in data["cases"]]==[5.88,5.92]
    for r in data["cases"]:
        metrics=r["metrics"]
        assert metrics["sample_count"]==768 and metrics["status"]=="completed"
        assert metrics["displacement_passes"]==(metrics["required_stiffness_nm_rad"]<=data["support_nm_rad"])
