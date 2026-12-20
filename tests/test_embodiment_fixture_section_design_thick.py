import json
from projects.manipulator import embodiment_fixture_section_design_thick as s


def test_two_offsets_and_actual_matched_section(monkeypatch):
    monkeypatch.setattr(s,"measure",lambda actual,**kw:(actual,kw))
    for phase in (0.,.5):
        assert s.simulate(phase)==(6.10,dict(matched_controller=True,velocity_phase=phase,
                                             support=1_823_289.3,adoption_updates=3))


def test_same_physical_controls_and_own_ratings():
    d=json.loads((s.ref.ROOT/"embodiment-fixture-section-design-thick-v1.json").read_bytes())
    archive=s.ref.frozen("embodiment-fixture-section-origin-matrix-v1.json",s.SOURCE)
    thick,=(c for c in archive["cases"] if c["actual_mm"]==c["indicated_mm"]==6.10)
    for c in d["cases"]:
        key="half" if c["velocity_phase"] else "zero"
        assert c["four_updates"]==thick[key]["metrics"]
        assert c["four_update_rating"]==thick["ratings"][key]
        assert c["archived_four_peak_support_nm_rad"]==archive[f"{key}_metrics_displacement_support_nm_rad"]
        assert c["estimated_mass_verified"] and not c["prefix_equality_verified"]
        three=c["three_updates"]
        assert three["run"]["width_height_wall_mm"]==[80,100,6.10]
        assert three["rating"]["passes"]==(three["peaks"]["displacement_m"]["displacement_m"]<=d["budget_m"])
