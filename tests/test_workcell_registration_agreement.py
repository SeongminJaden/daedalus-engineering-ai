import json

import pytest

from scripts.workcell_registration_agreement import ROOT, classify, study


def test_contact_fails_and_swapping_options_preserves_conflict():
    options = [dict(target_margins_um=m) for m in ([1,0,2,-1,1], [0,-1,1,2,1])]
    assert classify(options) == classify(options[::-1]) == dict(neither=[1], conflict=[0,3], both=[2,4])
    options[1]["target_margins_um"][1] = float("nan")
    with pytest.raises(ValueError):
        classify(options)


def test_source_identity_and_archived_partition():
    identity = study((ROOT/"complex-workcell-001.glb").read_bytes(), candidate=True)
    archive = json.loads((ROOT/"workcell-registration-agreement-v1.json").read_bytes())
    assert archive["matches_web_400"] and not identity["matches_web_400"]
    for a, b, old in zip(identity["cases"][:15], identity["cases"][15:], archive["cases"][:15], strict=True):
        assert a == old == dict(b, scene="source")
    for row in archive["cases"]:
        for tray in row["deferred_trays"].values():
            assert sorted(sum(tray.values(), [])) == list(range(5))
        assert sum(row["counts"].values()) == 5*len(row["deferred_trays"])
    assert [r["counts"]["conflict"] for r in archive["cases"]
            if r["scene"] == "visual" and r["limit_um"] == 5] == [0,2,10]
