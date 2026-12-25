import json
import pytest
from projects.manipulator import embodiment_clip_gain_transfer as study


def test_regenerate_without_refitting(monkeypatch):
    def forbidden(*args):
        pytest.fail("No evaluation-time fitting")
    monkeypatch.setattr(study.ancestor,"fit",forbidden)
    d=study.audit()
    assert (json.dumps(d,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()==study.ARCHIVE.read_bytes()


def test_prior_policy_gains_and_disjoint_goal_identity():
    old=json.loads(study.parent.ARCHIVE.read_text())
    new=json.loads(study.ARCHIVE.read_text())
    for key in ("kp_kd","limits","deadlines_s","drive","policy_sha256","payload_kg"):
        assert new[key]==old[key]
    assert new["goals"]==[[.4576,.1684,.0241],[.4394,.1888,.0253]]
    assert set(map(tuple,new["goals"])).isdisjoint(map(tuple,old["goals"]))
    for w,c in new["cases"].items():
        for key in ("design_sha256","release_sha256"):
            assert c[key]==old["cases"][w][key]


def test_matched_handoff_and_separate_failed_gates():
    new=json.loads(study.ARCHIVE.read_text())
    for c in new["cases"].values():
        if c["first"]["status"]!="passed":
            assert all(r["status"]=="blocked" and r["run"] is None for r in c["second"].values())
            continue
        boundary={k:c["first"]["run"]["trace"][-1][k] for k in study.rail.STATE}
        assert c["second_start"]==boundary
        for variant in c["second"].values():
            run=variant["run"]
            if run is None:
                assert variant["status"] in ("abstained","ik_failed")
                continue
            assert {k:run["trace"][0][k] for k in study.rail.STATE}==boundary
            assert run["trace"][-1]["reference_q_rad"]==c["second_ik"]["retarget_q_rad"]
            assert (variant["status"]=="passed")==all(run["checks"].values())
            assert study.source.digest(run["trace"])==run["trace_sha256"]
