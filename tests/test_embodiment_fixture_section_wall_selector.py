import json
import math
import pytest
from projects.manipulator import embodiment_fixture_section_wall_selector as s


def test_six_matched_cells_and_station02_coverage():
    archive=json.loads((s.ref.ROOT/"embodiment-fixture-section-wall-selector-v1.json").read_bytes())
    assert s.study()==archive
    for d in archive["designs"]:
        assert len(d["station01"])==6 and not d["failed_cases"]
        assert len(d["station02"]["cases"])==(6 if d["actual_wall_mm"]==5.9 else 0)
        assert d["worst_transfer_rms_m"]==max(r["transfer_rms_m"] for r in d["station01"])


def test_caps_are_inclusive_and_keep_all_ties_and_failure_reasons():
    designs=s.evidence()
    light=designs[0]["forearm_mass_kg"]
    assert not s.choose(designs,math.nextafter(light,-math.inf),3e6)["selected"]
    assert s.choose(designs,light,2_006_225)["selected"]==[dict(actual_wall_mm=5.90,updates=4)]
    assert s.choose(designs,.81,2_025_877)["selected"]==[dict(actual_wall_mm=5.90,updates=3)]
    failed=s.choose(designs,.77,2e6)
    assert all(len(c["reasons"])==2 for c in failed["checks"])
    tied=[dict(d,worst_transfer_rms_m=1.) for d in designs]
    assert len(s.choose(tied,1.,3e6)["selected"])==4
    assert not s.choose([dict(designs[0],failed_cases=["failure"])],1.,3e6)["selected"]
    with pytest.raises(ValueError):
        s.choose(designs,math.nan,3e6)
