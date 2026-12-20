import json

from scripts.workcell_jacket_two_views import ROOT, observations, study


def test_substitution_shared_across_scans():
    layout = "ACDAAABA"
    rows = list(observations(layout,list(range(8)),False))
    assert len(rows)==160
    for _,words,x,labels in rows:
        assert len(set(x))==5
        for word in words:
            assert len(set(zip(x,word,strict=True)))==5
        assert len(set(zip(x,labels,strict=True)))==5
    assert len(list(observations(layout,list(range(8)),True)))==40


def test_repeated_omission_and_unknown_omission_relation():
    data = study()
    assert data==json.loads((ROOT/"workcell-jacket-two-views-v1.json").read_bytes())
    for case in data["cases"]:
        same = case["same_missing"]
        assert same[1]["both"]==0
        assert case["different_unconfirmed"][0]["both"]==160
        for a,b in zip(case["different_missing"],case["different_unconfirmed"],strict=True):
            for k in ("first","both"):
                assert 0<=b[k]<=a[k]<=160
            assert a["both"]<=a["first"]
    spaced = data["cases"][1]
    assert spaced["different_missing"][1]["first"]==36
    assert spaced["different_unconfirmed"][1]["first"]==32
    assert spaced["different_unconfirmed"][1]["both"]==4
