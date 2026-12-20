import json
from projects.manipulator import embodiment_fixture_section_wall_tradeoff as s


def test_upper_bound_equality_and_missing_evidence():
    assert s.case_status(True,100000.,50000.,100000.,True)=="verified"
    assert s.case_status(True,100001.,50000.,100000.,True)=="unassessed_upper"
    assert s.case_status(True,100001.,50000.,100000.,False)=="failed_upper"
    assert s.case_status(True,100000.,60000.,None,False)=="failed_reserve"
    assert s.case_status(False,100000.,None,None,False)=="failed_rigid"


def test_artifact_and_station_controls():
    data=s.study()
    assert data==json.loads((s.ref.ROOT/"embodiment-fixture-section-wall-tradeoff-v1.json").read_bytes())
    decisions={(r["mass_cap_kg"],r["nominal_cap_nm_rad"]):r for r in data["decisions"]}
    r=decisions[.81,2070000]
    assert r["station01"]["selected_verified"]==[[5.9,3]]
    assert r["both_stations"]["selected_verified"]==[[6.1,3]]
    assert r["both_stations"]["unresolved_competitors"]==[[5.9,3]]
    r=decisions[.79,2050000]["both_stations"]
    assert not r["selected_verified"] and r["unresolved_competitors"]==[[5.9,4]]
    thin,= (c for c in r["checks"] if c["design"]==[5.9,4])
    assert thin["failed_cases"]==0 and thin["unassessed_cases"]==6
    resized=s.ref.frozen("embodiment-fixture-section-wall-resize-v1.json",s.SOURCE)
    for c in resized["decisions"]:
        if c["required_margin_nm_rad"]==s.FLOOR:
            expected=[[d["actual_wall_mm"],d["updates"]] for d in c["resized_selected"]]
            assert decisions[c["mass_cap_kg"],c["nominal_cap_nm_rad"]]["station01"]["selected_verified"]==expected
