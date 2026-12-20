import json
from projects.manipulator import embodiment_fixture_section_station_cross as s


def test_unconfirmed_and_failed_outcomes_are_retained():
    row=dict(status="completed",terminal=None,peaks={},dwell={"first_confirmed_s":None},
             transfer_rms_m=1.,required_stiffness_nm_rad=None)
    second=dict(row,transfer_rms_m=1.2)
    d=s.difference(row,second)
    assert d["first_confirmed_s"] is None and d["transfer_rms_m"]==1.2-1.
    assert all(v is None for v in s.difference(row,dict(second,status="stopped")).values())


def test_crossed_coverage_and_archive_provenance():
    data=json.loads((s.ref.ROOT/"embodiment-fixture-section-station-cross-v1.json").read_bytes())
    prior=s.ref.frozen("embodiment-fixture-section-station-transfer-v1.json",s.TRANSFER_SHA)
    matrix=s.ref.frozen("embodiment-fixture-section-origin-matrix-v1.json",s.SOURCE)
    cases={(c["indicated_mm"],c["velocity_phase"]):c for c in data["cases"]}
    assert len(cases)==4 and [tuple(k) for k in data["new_station02_cells"]]==list(s.MISSING)
    for c in prior["cases"]:
        assert cases[c["indicated_mm"],c["velocity_phase"]]==c
    for (reading,phase),c in cases.items():
        old,=(r for r in matrix["cases"] if (r["actual_mm"],r["indicated_mm"])==(5.9,reading))
        assert c["station01"]==old["half" if phase else "zero"]["metrics"]
    for e in data["reading_effects"]:
        a,b=(cases[v,e["velocity_phase"]][e["station"]] for v in (5.88,5.92))
        assert e["high_minus_low"]==s.difference(a,b)
