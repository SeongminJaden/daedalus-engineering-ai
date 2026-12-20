import json
from itertools import combinations

import pytest

from scripts.separator_probe_budget import DATA
from scripts.separator_probe_grid import solve, study, control
from scripts.separator_envelope import jackets
from scripts.separator_probes import required


@pytest.mark.parametrize("step,width",[(2,9),(4,9),(4,10),(5,11)])
def test_count_matches_exhaustive_small_grid(step,width):
    result=solve(20,width,step)
    for n in range(1,20//step):
        if any(max(b-a for a,b in zip((0,*xs),(*xs,20)))+1<width
               for xs in combinations(range(step,20,step),n)):
            assert result["planned"]["planes"]==n
            break
    else:
        pytest.fail("No feasible grid")
    assert not result["one_fewer"]["guaranteed"]


def test_quantized_layout_and_real_sections():
    r=study()
    assert r==json.loads((DATA/"separator-probe-grid-v1.json").read_bytes())
    assert [v["planned"]["planes"] for v in r["plans"]]==[25,28,28]
    assert [v["rounded"]["guaranteed"] for v in r["plans"]]==[True,False,False]
    assert r["plans"][1]["rounded"]["worst_gap_mm"]==46
    c=r["challenge"]
    center=jackets((DATA/"jacket-separator-001.glb").read_bytes())["cable-4"].bounds[:,2].mean()
    mesh=jackets(control(c["center_mm"]/1000))["cable-4"]
    for k in ("rounded","planned"):
        p=r["plans"][-1][k]
        xs=[x+10 for x in p["relative_mm"]]
        shifted=[(x+(-.5 if x<c["center_mm"] else .5))/1000 for x in xs]
        assert (required(mesh,center,shifted)>c["opening_mm"])==bool(p["shifted_hits"])==(k=="planned")
    for step in (3,50):
        with pytest.raises(ValueError):
            solve(100,46,step)
