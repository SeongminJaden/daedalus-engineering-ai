import json
from projects.manipulator import embodiment_development_task_geometry as model


def test_reproduction_and_handoff_geometry_agreement():
    path=model.task.model.DATA/"embodiment-development-task-geometry-v1.json"
    doc=json.loads(path.read_text())
    assert doc.pop("content_sha256")==model.task.model._digest(doc)==model.study()["content_sha256"]
    pre=model.task.postures.prior.load(*model.task.SOURCE)
    for case,approach in zip(doc["cases"],pre["cases"],strict=True):
        for name,key in (("original","original_candidate_sha256"),("selected",None)):
            identity=approach[key] if key else approach["selected"]["candidate_sha256"]
            c=next(c for c in approach["candidates"] if c["candidate_sha256"]==identity)
            ticks=case[name]["samples"]
            assert len(ticks)==28
            for chan,w in ticks[0]["worst"].items():
                assert w["margin_m"]==c["endpoint"]["worst"][chan]["margin"]
            assert [t["dynamic_status"] for t in ticks]==["endpoint_unassessed"]+["interior_estimate"]*26+["endpoint_unassessed"]
            assert all(t["primary_passes"]==(name=="selected") for t in ticks)
            assert all(not w["passes"] for t in ticks for w in t["failures"])
            if name=="original":
                assert all(any(w["channel"]=="ground_m" for w in t["failures"]) for t in ticks)
