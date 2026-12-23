import json
from pathlib import Path
import pytest
from projects.manipulator import embodiment_clone_timed_base_transfer as m


def test_checked_archive_and_preserved_knots():
    result=m.study()
    path=Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-clone-timed-base-transfer-v1.json"
    assert json.loads(json.dumps(result))==json.loads(path.read_text())
    assert result["acceleration_limit_rad_s2"] is None
    for c in result["cases"]:
        assert [k["time_s"] for k in c["knots"]]==[0,.5,1.,1.5]
        for v in c["variants"]:
            r=v["result"]
            assert r["trajectory_sha256"]==c["trajectory_sha256"]
            assert r["samples"]==73 and r["status"]=="pass"
            assert r["peak_acceleration_rad_s2"]==c["original_90mm_result"]["peak_acceleration_rad_s2"]
            assert len(r["joints"])==6


def test_failed_policy_trajectory_stays_unassessed(monkeypatch):
    load=m.dynamics.load
    def changed(name,sha):
        doc=load(name,sha)
        if name==m.dynamics.SOURCE:
            for pair in doc["pairs"]:
                pair["policies"]["learned"]["passes"]=False
        return doc
    monkeypatch.setattr(m.dynamics,"load",changed)
    for c in m.study()["cases"]:
        for v in c["variants"]:
            assert v["result"]["status"]=="upstream_failure" and "joints" not in v["result"]
