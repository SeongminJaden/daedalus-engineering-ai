import json
from copy import deepcopy
import pytest
from projects.manipulator import embodiment_arch_wall_corners as c


def archive():
    return json.loads((c.prior.previous.adapter.ROOT/"embodiment-arch-wall-corners-v1.json").read_text())


def test_independent_recompute_all_frozen_corner_responses():
    for group in archive()["groups"]:
        assert len(group["cases"])==2
        for case in group["cases"]:
            ref=c.prior.arms()[0]
            arm,_=c.corner.properties(ref,(50,70,case["wall_mm"]))
            loads=[c.corner.frozen_load(arm,case["peaks"][k]) for k in c.METRICS]
            assert [c.digest(x) for x in loads]==case["load_sha256"]
            assert {tuple(r["offset_mm"]) for r in case["corners"]}==set(c.corner.OFFSETS)
            for r in case["corners"]:
                changed,s=c.corner.properties(ref,r["dimensions_mm"])
                assert all(r[k]==v for k,v in c.corner.response(changed,s,*loads).items())


@pytest.mark.parametrize("key,value",[("side","wrong"),("time_s",-1),("peak_stress_pa",0)])
def test_witness_rejection(key,value):
    peaks=archive()["groups"][0]["cases"][1]["peaks"]
    wrong=deepcopy(peaks)
    wrong["peak_stress_pa"][key]=value
    with pytest.raises(ValueError):
        c.verify(wrong,peaks)
