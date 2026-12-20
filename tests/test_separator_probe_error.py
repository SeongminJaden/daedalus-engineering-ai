from itertools import product
import json

import pytest

from scripts.separator_probe_budget import DATA
from scripts.separator_probe_error import plan, study, control
from scripts.separator_envelope import jackets
from scripts.separator_probes import required


def test_strict_boundary_and_unresolvable_width():
    assert plan(102,12,1)["planes"]==10
    assert plan(102,12.001,1)["planes"]==9
    assert plan(100,2,1) is None
    assert plan(100,1,1) is None
    assert plan(1130,46,0)["planes"]==24
    with pytest.raises(ValueError):
        plan(100,3,-1)


def test_small_grid_error_corners_including_end_gaps():
    r=plan(40,10,1)
    xs=[r["first_mm"]+i*r["pitch_mm"] for i in range(r["planes"])]
    gaps=[]
    for errors in product([-1,1],repeat=len(xs)):
        positions=[0]+[x+e for x,e in zip(xs,errors)]+[40]
        gaps.append(max(b-a for a,b in zip(positions,positions[1:])))
    assert max(gaps)==pytest.approx(r["worst_gap_mm"])
    assert max(gaps)<10<=r["one_fewer_worst_gap_mm"]


def test_opposing_errors_reverse_the_smaller_layout():
    r=study()
    assert r==json.loads((DATA/"separator-probe-error-v1.json").read_bytes())
    assert r["blocked_mm"][1]-r["blocked_mm"][0]>=r["minimum_width_mm"]
    center=jackets((DATA/"jacket-separator-001.glb").read_bytes())["cable-4"].bounds[:,2].mean()
    mesh=jackets(control(r["center_mm"]/1000))["cable-4"]
    for c in r["challenges"]:
        assert c["nominal_hits"]>0
        assert c["guaranteed_hits"]==c["shifted_hits"]==int(c["planes"]==25)
        for key in ["nominal","shifted"]:
            xs=[x/1000 for x in c[key+"_mm"]]
            assert (required(mesh,center,xs)>r["opening_mm"])==bool(c[key+"_hits"])
