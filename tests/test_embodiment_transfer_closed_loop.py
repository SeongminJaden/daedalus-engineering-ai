import json

import pytest

from projects.manipulator import embodiment_transfer_closed_loop as replay


def test_adapter_rejects_changed_task_and_excluded_path():
    manifest,_ = replay.cmds.qualification.assets()
    task = manifest["tasks"][0]
    command = dict(status="unresolved_compensated_ik",command_ik=[])
    with pytest.raises(ValueError,match="qualified"):
        replay.adapter(None,task,{},command)
    task["start"]["position_m"][0] += .01
    with pytest.raises(ValueError,match="verified"):
        replay.adapter(None,task,{},dict(command,status="pass"))


def test_no_reserved_simulations_before_development_parity(monkeypatch):
    def mismatch(_):
        raise ValueError("prior differs")
    monkeypatch.setattr(replay,"parity",mismatch)
    monkeypatch.setattr(replay,"ProcessPoolExecutor",lambda **k:pytest.fail("Reserved simulation started"))
    with pytest.raises(ValueError,match="prior differs"):
        replay.study()


def test_archive_trials_and_roster():
    data=json.loads((replay.fixture.ROOT/"embodiment-transfer-closed-loop-v1.json").read_bytes())
    _,protocol=replay.cmds.qualification.assets()
    parity=data["development_parity"]
    source=replay.fixture.load(replay.SCHEDULE,parity["source_sha256"])
    old,=(c["trial"] for c in source["cases"] if c["assignment"]=="matched" and c["velocity_phase"]==0.)
    assert parity["sample_count"]==768
    assert replay.fixture.digest(old)==parity["archived_trial_sha256"]
    assert data["assigned_cases"]==len(data["roster"])==24
    if not parity["complete_value_parity"] or parity["canonical_digest_match"] is False:
        assert data["cases"] == [] and data["executed_cases"]==0
        assert all(r["status"]=="unexecuted" for r in data["roster"])
        assert parity["differing_fields"]
        assert parity["archived_summary"]==old
        assert replay.fixture.digest(parity["replayed_summary"])==parity["replay_trial_sha256"]
        return
    if parity["live_replay_sha256"] is None:
        assert parity["canonical_digest_match"] is None
        assert set(parity["compared_top_level_fields"])==set(old)
        assert parity["representation_differences"] == ["common_support_peaks"]
    else:
        assert parity["canonical_digest_match"]
        assert parity["live_replay_sha256"]==parity["archived_trial_sha256"]
    assert data["executed_cases"]==2
    assert sum(c["status"]=="unexecuted" for c in data["roster"])==22
    assert len({(c["task_id"],c["physical_wall_mm"],c["assignment"],c["velocity_phase"]) for c in data["roster"]})==24
    control=replay.fixture.load(replay.evidence.CONTROL,protocol["source_sha256"][replay.evidence.CONTROL])
    for c in data["cases"]:
        assert c["condition"]==protocol["evaluation_cells_per_target"][0]
        trial=c["trial"]
        score=replay.evidence.cell(0,trial,control)
        reasons=list(score["failure_reasons"])
        if not trial["run"]["fit"] or trial["run"]["fit"]["mass_kg"] is None:
            reasons.append("unassessed_payload_estimate")
        assert c["status"]==("fail" if reasons else "pass")
        assert c["failure_reasons"]==reasons
        assert any(r["task_id"]==c["task_id"] and r["status"]==c["status"] for r in data["roster"])

def test_nonmatching_parity_returns_blocked_roster(monkeypatch):
    monkeypatch.setattr(replay,"parity",lambda protocol:dict(complete_value_parity=False))
    monkeypatch.setattr(replay,"ProcessPoolExecutor",lambda **k:pytest.fail("Reserved simulation started"))
    data=replay.study()
    assert data["assigned_cases"]==24 and not data["executed_cases"]
    assert all(r["status"]=="unexecuted" for r in data["roster"])

def test_runtime_tuple_and_archived_list_have_same_canonical_value():
    got=dict(common_support_peaks=dict(corner_yz_sign=(-1,1)),sample_count=768,prefix_sha256="prefix")
    old=json.loads(json.dumps(got))
    receipt=replay.parity_summary(old,got,"test","source")
    assert receipt["complete_value_parity"] and receipt["canonical_digest_match"]
    assert receipt["live_replay_sha256"]==replay.fixture.digest(got)
