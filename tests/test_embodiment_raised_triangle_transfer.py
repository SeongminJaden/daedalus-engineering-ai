import json

import pytest

from projects.manipulator import embodiment_raised_triangle_transfer as study


def test_byte_reproduction():
    actual=json.dumps(study.audit(),sort_keys=True,separators=(",",":"),allow_nan=False)
    assert (actual+"\n").encode()==study.ARCHIVE.read_bytes()


def test_distinct_releases_and_fixed_denominators():
    report=json.loads(study.ARCHIVE.read_text())
    thin,thick=(report["cases"][w] for w in ("3.5","4.0"))
    assert thin["start_sha256"]!=thick["start_sha256"]
    for case in (thin,thick):
        assert sum(case["totals"].values())==case["denominator"]==3
        assert [m["goal_m"] for m in case["marks"]]==[[.443,.168,.033],[.463,.168,.033],[.453,.188,.033]]
        for m in case["marks"]:
            assert study.source.digest(m["start"])==case["start_sha256"]
            if m["run"] is None:
                assert m["status"] in ("blocked","excluded","abstained","ik_failed")
                continue
            r=m["run"]
            assert min(min(g.values()) for g in m["training_separation"].values())>=.004
            assert study.prep.baseline.parity.state(r["trace"][0])==m["start"]
            assert study.source.digest(r["trace"])==r["trace_sha256"]
            assert r["ticks"]==24
            assert (m["status"]=="passed")==all(m["gates"].values())


def test_start_failure_and_tamper():
    thick=study.source.radial.previous.pinned(study.parent.ARCHIVE,study.SHA)
    thick["approach"][1]["status"]="failed"
    assert study.approach_end(thick,False) is None
    thick["approach"][1]["status"]="passed"
    thick["approach"][1]["run"]["trace"][1]["q_rad"][1]+=.001
    with pytest.raises(ValueError,match="trace"):
        study.approach_end(thick,False)
