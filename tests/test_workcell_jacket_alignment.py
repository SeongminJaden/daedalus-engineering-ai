import json

import pytest

from scripts import workcell_jacket_alignment as alignment


def test_translation_and_unknown_omission():
    assert len(alignment.TEMPLATES)==25 and len(alignment.MAPS)==17
    z = (0,9,18,27)*2
    ordered,fitted = alignment.feasible(z,2.24)
    assert len(ordered)>1 and fitted=={alignment.links(z)}
    assert alignment.feasible(tuple(x-100 for x in z),2.24)==(ordered,fitted)
    assert alignment.feasible((0,9,18,27,90,99,108,117),2.26)==(set(),set())
    with pytest.raises(ValueError):
        alignment.feasible((0,9,8,27)*2,2.24)


def test_endpoint_coverage():
    data = alignment.study()
    assert data==json.loads((alignment.ROOT/"workcell-jacket-alignment-v1.json").read_bytes())
    for case in data["cases"]:
        low,high = case["tests"]
        assert low["pitch"]["correct"]==case["views"]*256
        assert high["pitch"]["correct"]>high["ordered"]["correct"]
        assert high["pitch"]["ambiguous"]>0
        for row in case["tests"]:
            for key in ("ordered","pitch"):
                assert row[key]["wrong"]==row[key]["inconsistent"]==0
                assert sum(row[key].values())==case["views"]*256
