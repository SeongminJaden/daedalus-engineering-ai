import json

import pytest

from projects.manipulator import embodiment_dowel_axis_transfer as study


def test_sealed_archive_reproduction_no_fitting(monkeypatch):
    def no_fit(*args):
        pytest.fail("Evaluation must use the frozen model")
    monkeypatch.setattr(study.prior, "fit", no_fit)
    monkeypatch.setattr(study.prior.learned, "fit", no_fit)
    report = study.audit()
    encoded = json.dumps(report, sort_keys=True, separators=(",", ":"), allow_nan=False)+"\n"
    assert encoded.encode() == study.ARCHIVE.read_bytes()
    assert report["task_sha256"] == study.source.digest(study.SITES)


def test_complete_counts_matched_starts_and_achieved_handoff():
    d = json.loads(study.ARCHIVE.read_text())
    assert len(d["cases"]) == 2
    for case in d["cases"].values():
        assert set(case["policies"]) == {"axis", "octant"}
        for result in case["policies"].values():
            first, last = result["legs"]
            assert result["required"] == 2
            assert study.source.digest(first["start"]) == case["start_sha256"]
            if first["status"] == "passed":
                final = first["outcome"]["run"]["trace"][-1]
                assert last["start"] == {k:final[k] for k in study.prior.rail.STATE}
            else:
                assert last["status"] == "blocked"
                assert last["start"] is None and last["outcome"] is None


def test_abstention_blocks_second_query_and_displacement_overlap_rejected():
    calls = []
    def abstain(state, goal):
        calls.append(goal)
        return dict(status="abstained",run=None)
    rows = study.sequence({"seed":1}, abstain)
    assert calls == [study.SITES[0][1]]
    assert [r["status"] for r in rows] == ["abstained","blocked"]
    with pytest.raises(ValueError, match="Overlapping"):
        study.edge.reject_overlap([.41,.3,.3],[.4,.3,.3],([],[[.01,0.,0.]]))
