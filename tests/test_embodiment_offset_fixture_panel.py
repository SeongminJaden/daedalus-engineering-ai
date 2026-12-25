from collections import Counter
import json
import numpy as np
from projects.manipulator import embodiment_offset_fixture_panel as study


def test_archive_without_fitting(monkeypatch):
    def refusal(*args,**kwargs):
        raise AssertionError("Evaluation called fit")
    monkeypatch.setattr(study.coverage.study,"fit",refusal)
    assert (json.dumps(study.audit(),sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()==study.ARCHIVE.read_bytes()


def test_full_factorial_and_initial_states():
    d=json.loads(study.ARCHIVE.read_bytes())
    trained=study.source.radial.previous.pinned(study.coverage.study.ARCHIVE,study.coverage.ADAPTER_SHA)
    assert d["seal_sha256"]==study.source.digest([study.SHA,trained["model"],study.SPEC])
    assert sorted(d["cases"])==sorted(study.SPEC["drives"])
    hashes=set()
    for drive in d["cases"].values():
        assert set(drive)==set(study.SPEC["families"])
        assert len({study.source.digest(c["start"]) for c in drive.values()})==1
        for family,c in drive.items():
            hashes.add(study.source.digest(c["start"]))
            assert c["request"]["goal_xyz"]==study.SPEC["families"][family]
    assert len(hashes)==2


def test_denominators_and_actual_outcomes():
    d=json.loads(study.ARCHIVE.read_bytes())
    rows=[r for drive in d["cases"].values() for r in drive.values()]
    assert d["denominator_per_policy"]==len(rows)==4
    for mode in ("frozen","adapted"):
        assert Counter(r["modes"][mode]["status"] for r in rows)==d["totals"][mode]
        for r in rows:
            m=r["modes"][mode]
            if m["execution_key"] is None:
                assert m["status"] in ("excluded","abstained") and (m["decision"] or {}).get("command_m") is None
            else:
                assert min(min(v.values()) for v in r["training_separation"].values())>=.004
                out=r["executions"][m["execution_key"]]
                assert out["status"]==m["status"]
                if out["run"]:
                    run=out["run"]
                    assert run["trace_sha256"]==study.source.digest(run["trace"])
                    assert run["passed"]==all(run["checks"].values())
                    for t in run["trace"]:
                        c=t["command"]
                        if c:
                            np.testing.assert_array_equal(c["applied_nm"],np.clip(c["requested_nm"],-4,4))
