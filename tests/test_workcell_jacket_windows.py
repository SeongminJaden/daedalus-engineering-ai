from collections import Counter, defaultdict
import json

import pytest

from scripts.workcell_jacket_windows import ROOT, score, sequence, study


def test_against_full_label_sequences():
    archive = json.loads((ROOT/"workcell-jacket-windows-v1.json").read_bytes())
    assert json.loads(json.dumps(study())) == archive
    for case in archive["cases"].values():
        colors = tuple(map(tuple,case["codes"]))
        labels = tuple(i%2 for i in range(8))
        for mode in ("directed","unknown_direction"):
            for row in case[mode]:
                width = row["width"]
                groups = defaultdict(Counter)
                for step in ([1] if mode=="directed" else [1,-1]):
                    for start in range(9-width):
                        ix = slice(start,start+width)
                        groups[colors[::step][ix]][labels[::step][ix]] += 1
                assert sum(max(c.values()) for c in groups.values()) == row["best_correct"]
                assert sum(sum(c.values()) for c in groups.values() if len(c)==1)==row["unambiguous"]


def test_reflection_and_controls():
    cases = study()["cases"]
    assert cases["export"]["symmetric"]
    for name in ("source","alternating"):
        assert all(r["unambiguous"]==r["views"] for r in cases[name]["unknown_direction"])
    for r in cases["export"]["unknown_direction"]:
        assert r["unambiguous"]==0 and 2*r["best_correct"]==r["views"]
    assert [r["unambiguous"] for r in cases["export"]["directed"]][:4]==[0,0,2,5]
    assert cases["grouped"]["unknown_direction"][4]["unambiguous"]==8


def test_unresolved_and_invalid_crops_rejected():
    row = json.loads((ROOT/"workcell-web-400-jacket-scan.json").read_bytes())["cases"]["source"]
    for change in ({"missed":1},{"colors_per_strand":[[]]*8},{"resolved_by_strand":[1]*8}):
        with pytest.raises(ValueError):
            sequence(dict(row,**change))
    for n in (0,9):
        with pytest.raises(ValueError):
            score("ABAAAABA",n,reversible=False)
