import json
from projects.manipulator import embodiment_development_wall_replay as model


def test_replayed_designs_endpoint_nulls_and_reuse_guard():
    path=model.model.DATA/"embodiment-development-wall-replay-v1.json"
    doc=json.loads(path.read_text())
    assert doc.pop("content_sha256")==model.model._digest(doc)==model.study()["content_sha256"]
    assert len({c["design_sha256"] for c in doc["cases"]})==9
    for c in doc["cases"]:
        assert c["tracking"]["full_sampled_path_passes"]
        assert c["tracking"]["within_tolerance_ticks"]==28
        assert sum(s["matched"] for s in c["matched_structure"])==28
        assert [d["step"] for d in c["dynamics"] if d["dynamic_passes"] is None]==[0,27]
        row=c["rollout"][1]
        dyn=c["dynamics"][1]
        beam=c["matched_structure"][1]["wall_screen_row"]
        ref=dict(row,row_id=beam["source_row_id"])
        assert model.load_match(row,dyn,ref,dyn,beam)
        assert not model.load_match(row,dyn,ref,dict(dyn,qdd_rad_s2=[100.]*6),beam)
