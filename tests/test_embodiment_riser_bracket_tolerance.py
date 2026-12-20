from fractions import Fraction as Q
import json
import pytest

from projects.manipulator import embodiment_riser_bracket_tolerance as model


def test_stack_limits_and_nominal_archive():
    root=model.bracket.sphere.sampled.feedback.runner.fixture.ROOT
    d=model.study()
    assert d==json.loads((root/"embodiment-riser-bracket-tolerance-v1.json").read_bytes())
    assert d["signed_gap_mm"]==[-.25,.25] and d["minimum_adjustment_mm"]["total_travel"]==.5
    assert d["minimum_projected_footprints"]["rim"]["area_mm2"]==21.
    assert d["minimum_projected_footprints"]["tool"]["area_mm2"]==28.
    for name,sign in (("worst_gap_witness",1),("worst_interference_witness",-1)):
        r=d[name]
        gap=Q(str(r["standoff_mm"]))-Q(str(r["length_mm"]))
        assert gap==sign*Q(1,4)
    assert model.study(0,0,1,.5)["full_geometry_guaranteed_without_adjustment"]
    assert not model.study(0,0,1.001,.5)["full_geometry_guaranteed_without_adjustment"]


def test_minimum_can_be_inside_tolerance_region_over_open_flange():
    outer=[(-5,5),(-5,5)]
    inner=[(-2,2),(-2,2)]
    r=model.footprint([1,1],[0,0],[4,4],outer,inner,outer)
    assert r["rim"]["area_mm2"]==0
    assert r["tool"]["area_mm2"]==4
    assert all(abs(x)<4 for x in r["rim"]["witness_center_yz_mm"])


@pytest.mark.parametrize("args",[(-1,0,0,0),(22,0,0,0),(0,22,0,0),(0,0,float("nan"),0)])
def test_invalid_stack(args):
    with pytest.raises(ValueError):
        model.study(*args)
