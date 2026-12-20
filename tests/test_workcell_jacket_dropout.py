import json

import pytest

from scripts.workcell_jacket_dropout import ROOT, predict, study, views


def test_frozen_lookup_failure_and_abstention():
    archive = json.loads((ROOT/"workcell-jacket-dropout-v1.json").read_bytes())
    assert study()==archive
    rows = {(c["condition"],c["allow_hidden_mark"]):c["scores"] for c in archive["cases"]}
    for series in rows.values():
        for r in series:
            assert r["correct"]+r["wrong"]+r["abstain"]==r["views"]==2*(9-r["width"])
    clean = rows["clean",False]
    assert all(r["correct"]==r["views"] for r in clean)
    assert rows["as_A",False][0]["wrong"]==rows["as_A",False][0]["contains_mark"]==6
    assert rows["unknown",False][0]["abstain"]==6
    assert rows["as_B",False][0]["abstain"]==4
    assert rows["clean",True][0]["correct"]==6
    assert all(r["abstain"]==r["views"] for r in rows["as_A",True])


def test_all_hidden_mark_replacements_preserve_correct_or_abstain():
    colors = "ABCAAABA"
    for width in range(3,9):
        table = list(views(colors,width))
        for code,label in table:
            for replacement in ("A","B","C",None):
                observed = tuple(replacement if c=="C" else c for c in code)
                assert predict(table,observed,"C",True) in (label,None)
    with pytest.raises(ValueError):
        list(views(colors,9))


def test_reversed_crop_witness():
    table = list(views("ABCAAABA",3))
    assert predict(table,"ABC","C",False)==0
    assert predict(table,"ABA","C",False)==1
    assert predict(table,"ABA","C",True) is None
