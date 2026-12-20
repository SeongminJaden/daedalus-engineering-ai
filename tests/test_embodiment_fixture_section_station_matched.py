import json
from projects.manipulator import embodiment_fixture_section_station_matched as s


def test_error_controls_and_reference_runs_preserved():
    report=json.loads((s.ref.ROOT/"embodiment-fixture-section-station-matched-v1.json").read_bytes())
    cross=s.ref.frozen("embodiment-fixture-section-station-cross-v1.json",s.CROSS_SHA)
    matrix=s.ref.frozen("embodiment-fixture-section-origin-matrix-v1.json",s.SOURCE)
    controls,=(c for c in matrix["cases"] if c["actual_mm"]==c["indicated_mm"]==5.90)
    cases={(c["indicated_mm"],c["velocity_phase"]):c for c in report["cases"]}
    assert len(cases)==6 and all(c in report["cases"] for c in cross["cases"])
    assert set(map(tuple,report["new_station02_cells"]))=={(5.90,0.),(5.90,.5)}
    for phase,key in ((0.,"zero"),(.5,"half")):
        assert cases[5.90,phase]["station01"]==controls[key]["metrics"]


def test_each_contrast_is_signed_against_own_exact_reading():
    report=json.loads((s.ref.ROOT/"embodiment-fixture-section-station-matched-v1.json").read_bytes())
    cases={(c["indicated_mm"],c["velocity_phase"]):c for c in report["cases"]}
    values=[]
    for r in report["signed_penalties"]:
        p=r["velocity_phase"]
        def terminal(w):
            return cases[w,p][r["station"]]["terminal"]["position_norm_m"]
        delta=terminal(r["indicated_mm"])-terminal(5.90)
        assert r["reading_minus_matched"]["terminal_m"]==delta
        values.append(delta)
    assert len(values)==8 and report["worst_observed_terminal_increase_m"]==max(values)
