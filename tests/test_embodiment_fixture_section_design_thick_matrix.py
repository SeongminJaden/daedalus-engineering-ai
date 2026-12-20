import json
from projects.manipulator import embodiment_fixture_section_design_thick_matrix as s


def test_only_new_perturbed_zero_cases(monkeypatch):
    monkeypatch.setattr(s,"measure",lambda actual,**kw:(actual,kw))
    for reading in s.READINGS:
        assert s.simulate(reading)==(6.1,dict(controller_wall_mm=reading,velocity_phase=0.,
                                              support=1_823_289.3,adoption_updates=3))


def test_complete_matrix_and_unchanged_controls():
    d=json.loads((s.ref.ROOT/"embodiment-fixture-section-design-thick-matrix-v1.json").read_bytes())
    half=s.ref.frozen("embodiment-fixture-section-design-thick-half-v1.json",s.HALF_SHA)
    assert len(d["cases"])==6 and all(row in d["cases"] for row in half["cases"])
    ref=s.ref.frozen("embodiment-fixture-section-origin-matrix-v1.json",s.SOURCE)
    for c in d["cases"]:
        key="half" if c["velocity_phase"] else "zero"
        old,=(r[key] for r in ref["cases"] if (r["actual_mm"],r["indicated_mm"])==(6.10,c["indicated_mm"]))
        assert old["metrics"]==c["four_updates"]
        assert c["archived_four_peak_support_nm_rad"]==ref[f"{key}_metrics_displacement_support_nm_rad"]
    for n in (3,4):
        assert d["summary"][str(n)]==s.summarize(d["cases"],n)
