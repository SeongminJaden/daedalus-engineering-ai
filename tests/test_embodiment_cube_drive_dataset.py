import json
import pytest
from projects.manipulator import embodiment_cube_drive_dataset as dataset


def test_canonical_round_trip_without_simulation_or_selection(monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("Must only read pinned outputs")
    monkeypatch.setattr(dataset.selection,"audit",forbidden)
    monkeypatch.setattr(dataset.selection.replay,"audit",forbidden)
    data = dataset.export()
    blob = dataset.ARCHIVE.read_bytes()
    assert dataset.encoded(data).encode() == blob
    assert dataset.validate(json.loads(blob)) == dict(episodes=8,choices=5,marks=16,unique_executions=8)


def test_decisions_only_use_development_and_share_execution_ids():
    data = json.loads(dataset.ARCHIVE.read_bytes())
    by_id = {e["id"]:e for e in data["episodes"]}
    assert len(by_id)==8
    keys = [m["execution_key"] for e in by_id.values() for m in e["outputs"]["marks"] if m["execution_key"]]
    assert len(keys)==12 and len(set(keys))==8
    for choice in data["choices"]:
        options=choice["inputs"]["development_episode_ids"]
        assert len(set(options))==4 and all(by_id[i]["role"]=="reused_selection_development" for i in options)
        selected=choice["outputs"]["chosen_development_episode"]
        evaluation=choice["outputs"]["evaluation_episode"]
        if selected:
            assert selected in options and evaluation not in options
            a,b=[by_id[i]["inputs"] for i in (selected,evaluation)]
            assert a["task_sha256"]!=b["task_sha256"] and a["start_sha256"]==b["start_sha256"]
            assert a["drive"]==b["drive"] and a["policy_sha256"]==b["policy_sha256"]
        else:
            assert evaluation is None and choice["outputs"]["evaluation_score"] is None


@pytest.mark.parametrize("edit",["source","duplicate","blocked_metric","success","leak","training","swap_control"])
def test_fail_closed_tamper(edit):
    d=json.loads(dataset.ARCHIVE.read_bytes())
    frozen=next(e for e in d["episodes"] if e["inputs"]["task"]=="faceplate" and e["inputs"]["policy"]=="frozen")
    mark=frozen["outputs"]["marks"][1]
    assert mark["status"]=="blocked" and mark["peak_requested_nm"] is None
    if edit=="source": d["execution_sha256"]="0"*64
    if edit=="duplicate": d["episodes"].append(frozen)
    if edit=="blocked_metric": mark["peak_requested_nm"]=0
    if edit=="success": mark["status"]="passed"
    if edit=="leak": d["choices"][0]["inputs"]["development_episode_ids"][0]=d["episodes"][-1]["id"]
    if edit=="training": d["training_permitted"]=True
    if edit=="swap_control": d["choices"][0]["outputs"]["evaluation_episode"]=frozen["id"]
    with pytest.raises(ValueError):
        dataset.validate(d)
