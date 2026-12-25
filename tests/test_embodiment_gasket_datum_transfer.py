import json
import pytest
from projects.manipulator import embodiment_gasket_datum_transfer as study


def test_exact_reproduction_without_choice_or_fit(monkeypatch):
    def forbidden(*a,**kw):
        pytest.fail("Prospective evidence cannot change the fit or selection")
    monkeypatch.setattr(study.cube,"fit",forbidden)
    monkeypatch.setattr(study.selection,"choose",forbidden)
    assert (json.dumps(study.audit(),sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()==study.ARCHIVE.read_bytes()


def test_protocol_identity_and_rejection(tmp_path,monkeypatch):
    protocol,selection,_,_,_=study.sealed_inputs()
    assert [s["goal_m"] for s in protocol["sites"]]==[[.446,.176,.029],[.455,.183,.033],[.451,.190,.022]]
    data=json.loads(study.ARCHIVE.read_bytes())
    for name,c in selection["choices"].items():
        assert data["scenarios"][name]["sealed_candidate"]==c["choice"]
        if c["choice"] is None:
            assert data["scenarios"][name]["selected_score"] is None
    protocol["sites"][0]["goal_m"][0]+=.001
    path=tmp_path/"protocol.json"
    path.write_text(json.dumps(protocol))
    monkeypatch.setattr(study,"PROTOCOL",path)
    with pytest.raises(ValueError):
        study.sealed_inputs()


def test_leg_roster_and_handoff():
    d=json.loads(study.ARCHIVE.read_bytes())
    for part,c in d["task"]["cases"].items():
        legs=c["modes"]["adapted"]["legs"]
        assert len(legs)==3 and study.source.digest(legs[0]["start"])==c["start_sha256"]
        for previous,current in zip(legs,legs[1:]):
            if previous["status"]=="passed":
                expected={k:previous["outcome"]["run"]["trace"][-1][k] for k in study.rail.STATE}
                assert current["start"]==expected
            else:
                assert current["status"]=="blocked" and current["outcome"] is None
        for scenario in d["scenarios"].values():
            assert scenario["all_observed_scores"][part+"/adapted"]["required"]==3
