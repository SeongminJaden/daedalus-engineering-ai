import json
import numpy as np
import pytest
from projects.manipulator import embodiment_bracket_datum_transfer as study


def test_byte_reproduction():
    assert (json.dumps(study.audit(),sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()==study.ARCHIVE.read_bytes()


def test_seal_and_shared_goal():
    d=json.loads(study.ARCHIVE.read_bytes())
    previous=study.source.radial.previous.pinned(study.choice.ARCHIVE,study.SHA)
    wall=previous["decisions"]["nominal_only"]["selected"]
    assert d["selection_sha256"]==study.source.digest([study.SPEC,wall,previous["designs"][wall]["design_sha256"]])
    assert d["selected_outcome"]==d["cases"][wall]["status"] and len(d["cases"])==2
    assert all(r["request"]["goal_xyz"]==[.449,.176,.041] for r in d["cases"].values())
    assert d["cases"]["3.5"]["start_sha256"]!=d["cases"]["4.0"]["start_sha256"]
    with pytest.raises(ValueError):
        study.task.axis.edge.reject_overlap(study.SPEC["goal_xyz"],[0,0,0],([study.SPEC["goal_xyz"]],[]))


def test_gates_and_nulls():
    d=json.loads(study.ARCHIVE.read_bytes())
    for c in d["cases"].values():
        assert study.source.digest(c["start"])==c["start_sha256"]
        r=c["run"]
        if r is None:
            assert c["status"] in ("excluded","ik_failed","abstained")
            continue
        assert r["trace_sha256"]==study.source.digest(r["trace"])
        assert study.mark.prep.baseline.parity.state(r["trace"][0])==c["start"]
        assert r["passed"]==all(r["checks"].values())
        for row in r["trace"]:
            if row["command"]:
                cmd=row["command"]
                np.testing.assert_array_equal(cmd["applied_nm"],np.clip(cmd["requested_nm"],-3.5,3.5))
    assert d["contact"] is None
