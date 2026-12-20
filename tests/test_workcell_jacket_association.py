import json

from scripts import workcell_jacket_association as s


def test_gap_in_translation_support_is_preserved():
    spans = [(-.12,-.04),(.04,.12)]
    intervals = [("true",.05,.06),("false",-.01,.01)]
    assert s.classify(intervals,spans,"true")=="correct"
    assert s.classify(intervals+[("false",-.11,-.06)],spans,"true")=="ambiguous"
    assert s.classify(intervals,[],"true")=="registration_rejected"
    assert s.classify(intervals,[(.2,.3)],"true")=="no_map"


def test_full_endpoint_grid():
    report = s.study()
    assert report==json.loads((s.ROOT/"workcell-jacket-association-v1.json").read_bytes())
    assert len(report["cases"])==4
    for row in report["cases"]:
        scans = (40 if row["repeat"] else 160)*256
        strict,robust = row["all"],row["two"]
        assert sum(strict.values())==sum(robust.values())==64*scans
        assert strict["registration_rejected"]==29*scans
        assert strict["wrong"]>0
        assert robust["wrong"]==robust["no_map"]==robust["registration_rejected"]==0
        assert robust["correct"]>strict["correct"] and robust["ambiguous"]>0
