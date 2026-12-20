import json

import pytest

from projects.manipulator import embodiment_transfer_closed_loop_v2 as study


def setup():
    manifest,protocol=study.v1.cmds.qualification.assets()
    return manifest,protocol,study.v1.fixture.load(study.PARENT,study.PARENT_SHA)


@pytest.mark.parametrize("change",["missing_hash","mismatched_hash","partial","prior_numerical_only"])
def test_direct_digest_gate_preserves_parent(monkeypatch,change):
    manifest,protocol,parent=setup()
    expected=parent["development_parity"]["archived_trial_sha256"]
    receipt=dict(complete_value_parity=True,canonical_digest_match=True,live_replay_sha256=expected,
                 archived_trial_sha256=expected,sample_count=768)
    if change=="missing_hash":
        receipt.pop("live_replay_sha256")
    elif change=="mismatched_hash":
        receipt["live_replay_sha256"]="0"*64
    elif change=="partial":
        receipt["sample_count"]=767
    else:
        receipt=parent["development_parity"]
    monkeypatch.setattr(study,"ProcessPoolExecutor",lambda **kwargs:pytest.fail("Unverified run started"))
    d=study.advance(manifest,protocol,parent,receipt)
    assert d["progress"]=="development_digest_parity_blocked"
    assert d["cases"]==parent["cases"] and d["roster"]==parent["roster"]
    assert d["added_cases"]==0 and d["executed_cases"]==2


def test_invalid_parent():
    m,p,parent=setup()
    parent["cases"].reverse()
    with pytest.raises(ValueError,match="coverage"):
        study.advance(m,p,parent,{})


def test_parent_link_and_frozen_outcomes():
    m,p,parent=setup()
    archive=json.loads((study.v1.fixture.ROOT/"embodiment-transfer-closed-loop-v2.json").read_bytes())
    receipt=archive["development_parity"]
    assert archive["parent_sha256"]==study.PARENT_SHA
    assert archive["cases"][:2]==parent["cases"] and archive["assigned_cases"]==len(archive["roster"])==24
    assert receipt["archived_trial_sha256"]==parent["development_parity"]["archived_trial_sha256"]
    if not study.direct_match(receipt,receipt["archived_trial_sha256"]):
        assert archive["cases"]==parent["cases"] and archive["roster"]==parent["roster"]
        return
    assert archive["executed_cases"]==4 and archive["added_cases"]==2
    assert sum(r["status"]=="unexecuted" for r in archive["roster"])==20
    for old,new in zip(archive["cases"][:2],archive["cases"][2:],strict=True):
        assert old["condition"]==p["evaluation_cells_per_target"][0]
        assert new["task_sha256"]==old["task_sha256"] and new["condition"]==p["evaluation_cells_per_target"][1]
        trial=new["trial"]
        if trial["prefix_count"]==old["trial"]["prefix_count"]==98:
            assert trial["prefix_sha256"]==old["trial"]["prefix_sha256"]
        control=study.v1.fixture.load(study.v1.evidence.CONTROL,p["source_sha256"][study.v1.evidence.CONTROL])
        score=study.v1.evidence.cell(0,trial,control)
        reasons=list(score["failure_reasons"])
        if not trial["run"]["fit"] or trial["run"]["fit"]["mass_kg"] is None:
            reasons.append("unassessed_payload_estimate")
        assert new["failure_reasons"]==reasons and new["status"]==("fail" if reasons else "pass")
