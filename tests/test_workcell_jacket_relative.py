from fractions import Fraction
import json

import pytest

from scripts.workcell_jacket_relative import ROOT, overlap_radius, study, views


def test_fractional_boundary_and_translation():
    assert overlap_radius([0,9,18],[0,9,27])==Fraction(9,4)
    assert overlap_radius([15,24,33],[-1,8,26])==Fraction(9,4)
    assert overlap_radius([0,9],[123,132])==0
    with pytest.raises(ValueError):
        overlap_radius([1],[1,2])


def test_first_overlap_has_a_shared_observation():
    report = study()
    assert report==json.loads((ROOT/"workcell-jacket-relative-v1.json").read_bytes())
    ref = json.loads((ROOT/"workcell-jacket-deletion-v1.json").read_bytes())
    for case in report["cases"]:
        crops = {tuple(ids):(code,label,x) for code,label,x,ids in
                 views(ref["layout"],ref["centers_mm"],case["width"])}
        pair = case["first_overlap"]
        ca,la,a = crops[tuple(pair["first"])]
        cb,lb,b = crops[tuple(pair["second"])]
        assert ca==cb and la!=lb
        delta = [x-y for x,y in zip(a,b,strict=True)]
        shift = (min(delta)+max(delta))/2
        shared = [(x+y+shift)/2 for x,y in zip(a,b,strict=True)]
        radius = Fraction(pair["radius_mm"])
        assert max(abs(x-m) for x,m in zip(a,shared,strict=True))==radius
        assert max(abs(y+shift-m) for y,m in zip(b,shared,strict=True))==radius
        assert all(r["continuous"]>=r["binned"] for r in case["results"])


def test_ideal_pitch_removes_boundary_advantage():
    report = study()
    assert report["cases"][0]["results"][2]==dict(radius_mm=2.25,continuous=14,binned=10)
    for case in report["ideal_pitch_boundary"]:
        row, = case["results"]
        assert row["continuous"]==row["binned"]
        assert case["first_overlap"]["radius_mm"]==2.25
