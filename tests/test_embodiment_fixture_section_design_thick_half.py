import json
from projects.manipulator import embodiment_fixture_section_design_thick_half as s


def test_reading_error_does_not_replace_actual_section(monkeypatch):
    monkeypatch.setattr(s,"measure",lambda actual,**kw:(actual,kw))
    for reading in s.READINGS:
        assert s.simulate(reading)==(6.10,dict(controller_wall_mm=reading,velocity_phase=.5,
                                              support=1_823_289.3,adoption_updates=3))


def test_reference_and_limiting_support_reading():
    d=json.loads((s.ref.ROOT/"embodiment-fixture-section-design-thick-half-v1.json").read_bytes())
    archived=s.ref.frozen("embodiment-fixture-section-design-thick-v1.json",s.THICK_SHA)
    exact,=(r for r in archived["cases"] if r["velocity_phase"]==.5)
    assert dict(indicated_mm=6.10,**exact) in d["cases"]
    assert [r["indicated_mm"] for r in d["cases"]]==[6.08,6.10,6.12]
    for row in d["cases"]:
        a=row["three_updates"]
        assert a["rating"]["passes"]==(a["peaks"]["displacement_m"]["displacement_m"]<=d["budget_m"])
        assert row["estimated_mass_verified"] and not row["prefix_equality_verified"]
    for summary in d["reading_comparisons"]:
        k=summary["schedule"]
        assert summary["assessed"]==3
        largest=max(c[k]["required_stiffness_nm_rad"] for c in d["cases"])
        assert summary["governing_readings_mm"]==[c["indicated_mm"] for c in d["cases"] if c[k]["required_stiffness_nm_rad"]==largest]
