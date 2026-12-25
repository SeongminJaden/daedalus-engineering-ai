import json
import pytest
from projects.manipulator import embodiment_focus_ladder_thick_replay as study


def test_byte_reproduction_on_changed_plant(monkeypatch):
    def forbidden(*args,**kwargs):
        pytest.fail("No model fitting")
    monkeypatch.setattr(study.cube,"fit",forbidden)
    assert (json.dumps(study.audit(),sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()==study.ARCHIVE.read_bytes()


def test_actual_release_and_changed_geometry():
    d=json.loads(study.ARCHIVE.read_bytes())
    fixed=json.loads(study.wall.ARCHIVE.read_bytes())
    assert d["properties"]==fixed["geometry"]["3.6"]
    assert d["properties"]["design_sha256"]!=fixed["geometry"]["3.5"]["design_sha256"]
    if d["hold"]:
        assert {k:d["movement"]["trace"][-1][k] for k in study.rail.STATE}=={k:d["hold"]["trace"][0][k] for k in study.rail.STATE}
    if d["release"]:
        assert {k:d["hold"]["trace"][-1][k] for k in study.rail.STATE}==d["release"]==d["legs"][0]["start"]
        assert d["release_sha256"]!=fixed["cases"][study.PART]["release_sha256"]
    else:
        assert all(leg["status"]=="blocked" for leg in d["legs"])
    if d["legs"][0]["status"]=="passed":
        assert d["legs"][1]["start"]=={k:d["legs"][0]["outcome"]["run"]["trace"][-1][k] for k in study.rail.STATE}


def test_independent_applied_torque_witness_and_refusal():
    d=json.loads(study.ARCHIVE.read_bytes())
    for leg,comparison in zip(d["legs"],d["comparison"],strict=True):
        run=(leg["outcome"] or {}).get("run")
        if not run:
            assert comparison["replay_peak_torque_nm"] is None
            continue
        commands=[r["command"] for r in run["trace"] if r["command"]]
        assert max(abs(v) for c in commands for v in c["requested_nm"])==comparison["replay_peak_torque_nm"]
        for c in commands:
            assert max(map(abs,c["applied_nm"]))<=d["limits"]["torque_cap_nm"]
        assert max(r["stress_pa"] for r in run["beam"])==comparison["replay_peak_stress_pa"]
    assert study.boundary(None,("completed",)) is None
    assert study.boundary({"trace":[],"trace_sha256":study.source.digest([]),"checks":{"completed":False}},("completed",)) is None
