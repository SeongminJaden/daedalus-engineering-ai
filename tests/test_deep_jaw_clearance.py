from fractions import Fraction as Q
from math import hypot
import json

import pytest

from scripts.deep_jaw_clearance import budget, compare, segment, study


def test_corner_projection_and_exact_contact():
    bounds = ((Q(-2),Q(0)),(Q(-2),Q(0)))
    start,end = (Q(0),Q(1)),(Q(1),Q(0))
    d,t,shift = segment(start,end,bounds)
    assert (d,t,shift) == (Q(1,2),Q(1,2),[Q(-1,2),Q(-1,2)])
    for ratio in (Q(99,100),Q(1),Q(101,100)):
        def translate(point):
            return [v+ratio*s for v,s in zip(point,shift)]
        squared,_,_ = segment(translate(start),translate(end),bounds)
        assert squared == max(Q(0),1-ratio)**2/2


def test_wall_limit_and_existing_collision():
    path = [[-.003,.25],[.003,.25]]
    result = budget(path,[],1.,.25,.0004)
    assert result["obstacle"] == "left" and result["minimum_gap_nm"] == 250000000
    with pytest.raises(ValueError,match="touches"):
        budget(path,[[0.,.25,-.001,.001]],1.,.25,.0004)


def test_frozen_paths_and_contact_offsets():
    report = study()
    assert report == json.loads((compare.ROOT/"workcell-deep-jaw-clearance-v1.json").read_bytes())
    assert len(report["results"]) == 2
    for row in report["results"]:
        assert row["segment"] == 1 and 0 < row["fraction"] < 1
        assert row["minimum_gap_nm"] == pytest.approx(.75*row["width_um"],rel=1e-5)
        assert hypot(*row["contact_offset_zx_nm"]) == pytest.approx(row["minimum_gap_nm"])
        assert [v["positive_clearance"] for v in row["trials"]] == [True,False,False]
