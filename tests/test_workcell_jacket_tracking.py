import json

from scripts import workcell_jacket_tracking as track


def test_unresolved_fourth_match_and_ties():
    a = [0,9,18,27]
    b = [0,9,18,31.52]
    assert len(track.associate(a,b,4.47))==3
    assert track.associate(a,b,4.47,reject_within=4.52) is None
    assert len(track.associate(a,b,4.52))==4
    assert track.nearest(9,[8,10]) is None
    assert track.associate(a,[0,9,18,36],4.47,reject_within=4.52)=={(0,0),(1,1),(2,2)}


def test_archive_and_false_nonmatches():
    data = track.study()
    assert data==json.loads((track.ROOT/"workcell-jacket-tracking-v1.json").read_bytes())
    for case in data["cases"]:
        baseline,tight,wide,guard = case["tests"]
        n = case["views"]*256
        assert baseline["correct"]==n
        assert wide["wrong"]>0
        assert guard["wrong"]==0 and 0<guard["correct"]<n
        assert bool(tight["wrong"])==case["repeat"]
        for row in case["tests"]:
            assert row["correct"]+row["wrong"]+row["abstain"]==n
