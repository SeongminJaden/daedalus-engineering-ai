import json
from itertools import product

from scripts.workcell_jacket_matches import ROOT, links, study


def test_pair_indices_do_not_depend_on_absolute_position():
    for a,b in product(range(5),repeat=2):
        first = [i for i in range(5) if i!=a]
        second = [i for i in range(5) if i!=b]
        expected = {(first.index(i),second.index(i)) for i in set(first)&set(second)}
        assert links([500-9*i for i in first+second])==expected
        assert len(expected)==(4 if a==b else 3)


def test_partial_matches_are_not_a_complete_map():
    report = study()
    assert report==json.loads((ROOT/"workcell-jacket-matches-v1.json").read_bytes())
    for c,positive in zip(report["cases"],[108,112],strict=True):
        low,high=c["tests"]
        assert low["partial"][0]["all_choices_resolve"]==low["views"]==160
        assert high["partial"][0]["all_choices_resolve"]==4
        assert high["partial"][-1]["all_choices_resolve"]==positive
        assert high["complete_map"]==160
        for t in (low,high):
            for key in ("all_choices_resolve","some_choice_resolves"):
                counts=[r[key] for r in t["partial"]]
                assert counts==sorted(counts) and counts[-1]<=t["complete_map"]
            for row in t["partial"]:
                assert row["all_choices_resolve"]<=row["some_choice_resolves"]
                assert row["resolved_subsets"]<=row["subsets"]
