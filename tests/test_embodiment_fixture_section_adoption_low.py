import json
from projects.manipulator import embodiment_fixture_section_adoption_low as s


def test_frozen_under_reading_and_rating(monkeypatch):
    monkeypatch.setattr(s,"measure",lambda wall,**kw:(wall,kw))
    for phase in (0.,.5):
        assert s.simulate(phase)==(5.90,dict(controller_wall_mm=5.88,velocity_phase=phase,support=1_806_542.1,adoption_updates=3))


def test_same_rating_both_schedules_separately_labeled_displacements():
    d=json.loads((s.ref.ROOT/"embodiment-fixture-section-adoption-low-v1.json").read_bytes())
    old=s.ref.frozen("embodiment-fixture-section-origin-matrix-v1.json",s.SOURCE)
    prior,=(r for r in old["cases"] if (r["actual_mm"],r["indicated_mm"])==(5.90,5.88))
    for c in d["cases"]:
        key="half" if c["velocity_phase"] else "zero"
        assert c["four_updates"]==prior[key]["metrics"]
        assert c["archived_four_peak_support_nm_rad"]==old[f"{key}_metrics_displacement_support_nm_rad"]
        assert c["three_peak_support_nm_rad"]==s.EFFECTIVE
        three=c["three_updates"]
        for label,bounds in (("three",three["stiffness_interval_nm_rad"]),("four",c["four_interval_nm_rad"])):
            lo,hi=bounds
            assert c["rating_checks"][label]["passes"]==(lo<=s.EFFECTIVE and (hi is None or s.NOMINAL<=hi))
        assert c["rating_checks"]["three"]["passes"]==(three["peaks"]["displacement_m"]["displacement_m"]<=d["budget_m"])
