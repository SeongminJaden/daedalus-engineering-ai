import json
import pytest
from projects.manipulator import embodiment_focus_ladder_transfer as study


def test_regeneration_without_fit(monkeypatch):
    def forbidden(*args,**kwargs):
        pytest.fail("A prospective test must not fit the policy")
    monkeypatch.setattr(study.cube,"fit",forbidden)
    assert (json.dumps(study.audit(),sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()==study.ARCHIVE.read_bytes()


def test_seal_and_protocol_tampering(tmp_path,monkeypatch):
    spec=study.sealed_inputs()
    assert [s["goal_m"] for s in spec["sites"]]==[[.443,.181,.032],[.457,.185,.017]]
    c=spec["scenarios"]["lower_torque"]
    assert "ak10" in c["pooled"] and "ak80" in c["original"]
    spec["scenarios"]["lower_torque"]["pooled"]=c["original"]
    p=tmp_path/"protocol.json"
    p.write_text(json.dumps(spec))
    monkeypatch.setattr(study,"PROTOCOL",p)
    with pytest.raises(ValueError):
        study.sealed_inputs()


def test_same_evidence_for_both_sealed_rules_and_real_handoff():
    d=json.loads(study.ARCHIVE.read_bytes())
    spec=study.sealed_inputs()
    assert d["task"]["goals_m"]==[s["goal_m"] for s in spec["sites"]]
    for name,s in d["scenarios"].items():
        for rule,v in s["comparison"].items():
            assert v["candidate"]==spec["scenarios"][name][rule]
            assert v["score"]==(s["all_observed_scores"][v["candidate"]] if v["candidate"] else None)
    for case in d["task"]["cases"].values():
        a,b=case["modes"]["adapted"]["legs"]
        assert study.source.digest(a["start"])==case["start_sha256"]
        if a["status"]=="passed":
            assert b["start"]=={k:a["outcome"]["run"]["trace"][-1][k] for k in study.rail.STATE}
        else:
            assert b["status"]=="blocked" and b["outcome"] is None
