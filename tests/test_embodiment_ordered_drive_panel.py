import json
import pytest
from projects.manipulator import embodiment_ordered_drive_panel as study


def test_reproduction():
    data=json.dumps(study.audit(),sort_keys=True,separators=(",",":"),allow_nan=False)+"\n"
    assert data.encode()==study.ARCHIVE.read_bytes()


def test_preselected_before_evaluation():
    d=json.loads(study.ARCHIVE.read_bytes())
    folds=study.source.radial.previous.pinned(study.development.ARCHIVE,study.parent.DEVELOPMENT_SHA)
    choices=study.parent.select_from_development(folds)
    assert choices==d["choices"] and study.source.digest([study.PROTOCOL,choices])==d["seal_sha256"]
    assert len(set(tuple(g) for task in study.FAMILIES.values() for g in task))==4
    for k,s in choices.items():
        out=d["outcomes"][k]
        assert out["selected"]==s["candidate"]
        if out["selected"] is None:
            assert out["selected_status"]=="abstained"


def test_handoffs_blocking_and_budget():
    d=json.loads(study.ARCHIVE.read_bytes())
    keys=[]
    for part,c in d["cases"].items():
        for name,f in c["families"].items():
            first,second=f["legs"]
            assert [first["goal_m"],second["goal_m"]]==study.FAMILIES[name]
            assert study.source.digest(first["start"])==c["identity"]["start_sha256"]
            if first["status"]=="passed":
                end=first["outcome"]["run"]["trace"][-1]
                assert all(second["start"][k]==end[k] for k in study.rail.STATE)
            else:
                assert second["status"]=="blocked" and second["outcome"] is None
            for leg in f["legs"]:
                outcome=leg["outcome"]
                if outcome and outcome["run"]:
                    assert study.source.digest(outcome["run"]["trace"])==outcome["run"]["trace_sha256"]
                    keys.append(outcome["execution_key"])
    assert len(keys)==len(set(keys))
    with pytest.raises(ValueError):
        study.score([],1,{})
    assert study.score([{"status":"abstained"},{"status":"blocked"}],1,{})["status"]=="failed_task"
