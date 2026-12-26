from copy import deepcopy
import hashlib
import pytest
from projects.manipulator import embodiment_key_tray_dataset as study


def test_independent_portable_reconstruction(tmp_path,monkeypatch):
    data=study.export()
    path=tmp_path/"paired.json"
    path.write_text(study.dataset.prior.encoded(data))
    assert hashlib.sha256(path.read_bytes()).hexdigest()==study.EXPORT_SHA
    monkeypatch.setattr(study.dataset,"ROOT",tmp_path/"no-sources")
    outcome=study.consume(path)
    assert outcome==data["recorded_decision"]
    assert outcome["primary_first_mark"]["historical_choice"]=="4.1"
    assert outcome["exploratory_full_route"]["historical_choice"] is None
    assert all(r["observed_eligible"]==["4.1"] for r in outcome.values())
    assert outcome["exploratory_full_route"]["scores"]["4.0"]["complete_elapsed_s"] is None


def test_unique_trajectories_and_blocked_label():
    data=study.export()
    a,b=(data["cases"][w] for w in ("4.0","4.1"))
    assert a["group_id"]==b["group_id"] and a["episode_id"]!=b["episode_id"]
    assert a["role"]=="retrospective_comparator" and b["role"]=="prospectively_selected_design"
    traces=[r["trace_sha256"] for c in (a,b) for k,r in c["phases"].items() if k.startswith("mark") and r.get("trace_sha256")]
    assert len(traces)==len(set(traces))==3
    blocked=a["marks"][1]
    assert blocked["blocked_by_first_mark_failures"]==["stress_pa"] and blocked["policy"] is None
    assert a["phases"]["mark_1"]["status"]=="passed" and a["phases"]["mark_2"]["metrics"] is None
    assert b["marks"][1]["start_sha256"]==b["marks"][0]["continued_state_sha256"]


@pytest.mark.parametrize("change",["fabricate","selection","lineage"])
def test_consumer_rejects_forged_evidence(tmp_path,change):
    d=study.export()
    if change=="fabricate":
        d["cases"]["4.0"]["marks"][1]=deepcopy(d["cases"]["4.1"]["marks"][1])
    elif change=="selection":
        d["prior_choices"]["exploratory_full_route"]="4.1"
    else:
        d["cases"]["4.0"]["release_sha256"]=d["cases"]["4.1"]["release_sha256"]
    path=tmp_path/"altered.json"
    path.write_text(study.dataset.prior.encoded(d))
    with pytest.raises(ValueError,match="digest"):
        study.consume(path)
