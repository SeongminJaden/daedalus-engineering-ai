import json

import numpy as np

from scripts.workcell_alternate_bound import ROOT, TARGETS, alternatives, replay, study


def test_alternate_pair_matches_direct_refit_on_source():
    raw = (ROOT/"complex-workcell-001.glb").read_bytes()
    records = json.loads((ROOT/"workcell-command-witness-v1.json").read_bytes())["records"]
    swapped = [dict(w,markers=[2,6] if w["markers"]==[0,8] else [0,8],
                    marker_offsets_um=[[0.,0.]]*2) for w in records]
    for rows,ref in zip(alternatives(raw,raw,records,True),replay(raw,raw,swapped,True),strict=True):
        np.testing.assert_allclose(rows[0]["margins_um"],ref["margins_um"],atol=1e-7)
        assert all(r["tray_clear"] for r in rows)
    assert not study(raw,candidate=True)["cases"]


def test_whole_tray_versus_local_recovery():
    saved = json.loads((ROOT/"workcell-alternate-bound-v1.json").read_bytes())
    cases = saved["cases"]
    assert len(cases) == 14
    assert [sum(r["visual"][j]["tray_clear"] for r in cases) for j in range(4)] == [9,5,5,0]
    for r in cases:
        assert all(x["tray_clear"] for x in r["source"])
        gaps = np.array([x["margins_um"] for x in r["visual"]])
        assert np.all(np.diff(gaps,axis=0)<=1e-9)
        for target in r["affected"]:
            assert (gaps[-1,TARGETS.index(target)]>0) == (r["tray"]=="3")
