import json

import pytest

from scripts import workcell_jacket_registration as reg
from scripts.workcell_jacket_alignment import feasible


def test_interval_membership_matches_direct_coordinate_shift():
    z = (2.26,6.74,20.26,33.74, -2.26,11.26,24.74,38.26)
    for shift in (-0.1,0.,0.1):
        shifted = z[:4]+tuple(v+shift for v in z[4:])
        for correction in (-0.1,-0.05,0.,0.05,0.1):
            maps = {m for m,lo,hi in reg.bounds(shifted,2.26) if lo<=correction<=hi}
            direct = shifted[:4]+tuple(v-correction for v in shifted[4:])
            assert maps==feasible(direct,2.26)[1]
    with pytest.raises(ValueError):
        list(reg.bounds(z,5))


def test_translation_tolerance_preserves_truth_on_endpoint_grid():
    report = reg.study()
    assert report==json.loads((reg.ROOT/"workcell-jacket-registration-v1.json").read_bytes())
    for case in report["cases"]:
        base,left,left_guard,right,right_guard = case["tests"]
        for raw,guard in ((left,left_guard),(right,right_guard)):
            assert raw["wrong"]>0 and raw["inconsistent"]>0
            assert guard["wrong"]==guard["inconsistent"]==0
            assert guard["correct"]+guard["ambiguous"]==base["correct"]+base["ambiguous"]
            assert guard["correct"]>raw["correct"]
