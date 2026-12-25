import json

import pytest

from projects.manipulator import embodiment_locking_collar_transfer as study


def test_replay_matches_archive_without_fit(monkeypatch):
    def refuse(*args, **kwargs):
        pytest.fail("Prospective replay attempted to train")

    monkeypatch.setattr(study.cube, "fit", refuse)
    actual = study.audit()
    assert (json.dumps(actual, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n").encode() == study.ARCHIVE.read_bytes()


def test_decision_sealed_before_outcomes_and_missing_folds_refused():
    data = json.loads(study.ARCHIVE.read_bytes())
    folds = study.source.radial.previous.pinned(study.history.ARCHIVE, study.FOLDS_SHA)
    sealed = study.stable_choices(folds)
    assert study.source.digest([data["protocol"], sealed]) == data["decision_seal_sha256"]
    assert data["protocol"]["goal_m"] == [[.454, .174, .028], [.442, .185, .034]]
    assert all(data["choices"][k]["candidate"] == row["candidate"] for k, row in sealed.items())
    folds["scenarios"]["registered"]["folds"].pop("gasket")
    with pytest.raises(ValueError, match="Missing development fold"):
        study.stable_choices(folds)


def test_commissioned_releases_requests_and_achieved_handoffs():
    data = json.loads(study.ARCHIVE.read_bytes())
    cases = data["task"]["cases"]
    assert len(cases) == len({c["start_sha256"] for c in cases.values()}) == 2
    for case in cases.values():
        first, second = case["modes"]["adapted"]["legs"]
        assert study.source.digest(first["start"]) == case["identity"]["start_sha256"]
        assert [first["deadline_s"], second["deadline_s"]] == [.5, 1.]
        if first["status"] == "passed":
            last = first["outcome"]["run"]["trace"][-1]
            assert second["start"] == {key: last[key] for key in study.rail.STATE}
        else:
            assert second["status"] == "blocked" and second["outcome"] is None
        for leg in (first, second):
            out = leg["outcome"]
            if out and out.get("decision"):
                assert min(out["training_separation"].values()) >= .004
                if out["run"]:
                    assert (leg["status"] == "passed") == all(out["run"]["checks"].values())
                    assert study.source.digest(out["run"]["trace"]) == out["run"]["trace_sha256"]
