import json
import pytest

from scripts.separator_probe_budget import DATA, count, study, control
from scripts.separator_envelope import jackets
from scripts.separator_probes import required


def test_exact_division_needs_strict_spacing():
    assert count(100,10)==10
    assert count(100,10.001)==9
    assert count(100,100)==1
    for width in [0,-1,101,float("nan")]:
        with pytest.raises(ValueError):
            count(100,width)


def test_shifted_intervals_and_gap_challenges():
    r=study()
    assert r==json.loads((DATA/"separator-probe-budget-v1.json").read_bytes())
    assert r["required_planes"]==24 and r["minimum_width_mm"]==46
    assert all(row["meets_width_assumption"] for row in r["rows"]+r["central_gap_challenges"])
    assert r["misses"]=={"23":0,"24":0}
    earlier=json.loads((DATA/"separator-probe-transfer-v1.json").read_bytes())
    assert [x["sha256"] for x in r["rows"]]==[x["sha256"] for x in earlier["rows"]]
    center=jackets((DATA/"jacket-separator-001.glb").read_bytes())["cable-4"].bounds[:,2].mean()
    for row in r["central_gap_challenges"]:
        mesh=jackets(control(row["center_mm"]/1000))["cable-4"]
        for k,xs in r["positions_mm"].items():
            detected=required(mesh,center,[x/1000 for x in xs])>r["opening_mm"]
            assert detected==bool(row["hits"][k])==(k=="24")
