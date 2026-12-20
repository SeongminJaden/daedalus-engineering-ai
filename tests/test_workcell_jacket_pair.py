from hashlib import sha256
from itertools import combinations
import json

from scripts.workcell_jacket_pair import ROOT, study


def test_reproduce_fixture_and_coverage(tmp_path):
    path = tmp_path/"pair.glb"
    result = study(path)
    assert result == json.loads((ROOT/"workcell-jacket-pair-v1.json").read_bytes())
    assert path.read_bytes() == (ROOT/"jacket-pair.glb").read_bytes()
    assert sha256(path.read_bytes()).hexdigest() == result["fixture_sha256"]
    assert result["rays"]==936 and result["selected"]==[1,2]
    assert result["scores"][2]["worst"]==8
    assert all(r["views"]==r["worst"] for r in result["scores"][4:])
    assert all(r["worst"]==0 for r in result["single_control"])


def test_independent_opposite_label_collisions():
    data = json.loads((ROOT/"workcell-jacket-pair-v1.json").read_bytes())
    assert [tuple(r["indices"]) for r in data["cases"]]==list(combinations(range(8),2))
    for case in data["cases"]:
        layout = case["layout"]
        for width, accepted in enumerate(case["worst_accepted"],1):
            possible = [set(),set()]
            for direction,seq in enumerate((layout,layout[::-1])):
                for start in range(9-width):
                    word = seq[start:start+width]
                    group = possible[(start+direction)%2]
                    group.add(word)
                    for code in "CD":
                        for substitute in "AB":
                            group.add(word.replace(code,substitute))
                    for i in range(width):
                        group.add(word[:i]+"?"+word[i+1:])
            assert (not possible[0].intersection(possible[1])) == (accepted==2*(9-width))
            assert (accepted==2*(9-width)) == (width>=case["minimum_width"])
