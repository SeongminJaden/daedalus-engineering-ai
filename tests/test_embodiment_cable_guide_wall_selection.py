import json
import pytest
from projects.manipulator import embodiment_cable_guide_wall_selection as study


def test_byte_reproduction():
    assert (json.dumps(study.audit(),sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()==study.ARCHIVE.read_bytes()


def test_development_only_selector_and_missing_observations():
    a=json.loads(study.choice.ARCHIVE.read_bytes())
    b=json.loads(study.parent.ARCHIVE.read_bytes())
    rule=study.fit_rule(a,b)
    d=json.loads(study.ARCHIVE.read_bytes())
    assert rule==d["rule"] and rule["picks"]=={"free_space":"3.5","nominal_contact":"4.0"}
    assert d["selection_sha256"]==study.source.digest([rule,study.SPEC,"3.5"])
    for c in b["cases"].values():
        c.update(run=None,status="abstained")
    assert study.fit_rule(a,b)["picks"]["free_space"] is None
    b["task_sha256"]=a["task_sha256"]
    with pytest.raises(ValueError):
        study.fit_rule(a,b)


def test_separate_goal_and_release_identity():
    d=json.loads(study.ARCHIVE.read_bytes())
    bracket=json.loads(study.parent.ARCHIVE.read_bytes())
    assert d["task_sha256"]!=bracket["task_sha256"]
    for wall,c in d["cases"].items():
        previous=bracket["cases"][wall]
        assert c["start"]==previous["start"] and c["design_sha256"]==previous["design_sha256"]
        assert c["request"]["goal_xyz"]==[.453,.178,.035]!=previous["request"]["goal_xyz"]
        r=c["run"]
        if r:
            assert r["trace_sha256"]==study.source.digest(r["trace"])
            assert r["passed"]==all(r["checks"].values())
        else:
            assert c["status"] in {"excluded","abstained","ik_failed"}
    assert d["selected_status"]==d["cases"][d["selected_wall"]]["status"]
