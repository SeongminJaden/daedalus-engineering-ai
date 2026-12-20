import json
from itertools import product

import pytest

from scripts.separator_envelope import jackets
from scripts.separator_probe_budget import DATA
from scripts.separator_probe_shift import layout, study, control
from scripts.separator_probes import required


@pytest.mark.parametrize("shared,independent",[(1,0),(.5,.5),(0,1)])
def test_corner_errors(shared,independent):
    plan=layout(40,10,shared,independent)
    xs=[plan["first_mm"]+i*plan["pitch_mm"] for i in range(plan["planes"])]
    worst=0
    for signs in product([-1,1],repeat=len(xs)+1):
        positions=[0]+[x+shared*signs[0]+independent*s for x,s in zip(xs,signs[1:])]+[40]
        worst=max(worst,max(b-a for a,b in zip(positions,positions[1:])))
    assert worst==pytest.approx(plan["worst_gap_mm"])
    assert worst<10<=plan["one_fewer_gap_bound_mm"]


def test_invalid_error_regime():
    for c,e in ((-1,0),(0,5),(6,0),(0,float("nan"))):
        with pytest.raises(ValueError):
            layout(40,10,c,e)


def test_boundary_and_central_displacements():
    r=study()
    assert r==json.loads((DATA/"separator-probe-shift-v1.json").read_bytes())
    assert [p["planes"] for p in r["plans"]]==[24,24,25,25]
    edge,middle=r["challenges"]
    assert [v["shared_plus_one_hits"] for v in edge["checks"]]==[0,1,1,1]
    assert [v["opposing_one_hits"] for v in middle["checks"]]==[0,0,1,1]
    center=jackets((DATA/"jacket-separator-001.glb").read_bytes())["cable-4"].bounds[:,2].mean()
    for case in r["challenges"]:
        mesh=jackets(control(case["center_mm"]/1000))["cable-4"]
        for plan,check in zip(r["plans"],case["checks"],strict=True):
            xs=[10+plan["first_mm"]+i*plan["pitch_mm"] for i in range(plan["planes"])]
            for key,offset in (("shared_plus_one_hits",lambda x:1),("opposing_one_hits",lambda x:-1 if x<case["center_mm"] else 1)):
                hit=required(mesh,center,[(x+offset(x))/1000 for x in xs])>r["opening_mm"]
                assert hit==bool(check[key])
