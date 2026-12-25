import json

import pytest

from projects.manipulator import embodiment_drive_family_folds as history
from projects.manipulator import embodiment_bayonet_socket_transfer as study


def test_reproduce_without_fit(monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("Evaluation attempted to fit the adapter")
    monkeypatch.setattr(study.cube, "fit", forbidden)
    expected = json.dumps(study.audit(), sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n"
    assert expected.encode() == study.ARCHIVE.read_bytes()


def test_sealed_selection_uses_development_only():
    data = study.source.radial.previous.pinned(study.development.ARCHIVE, study.DEVELOPMENT_SHA)
    outputs = json.loads(study.ARCHIVE.read_bytes())
    choices = study.select_from_development(data)
    assert study.source.digest([outputs["protocol"], choices]) == outputs["decision_seal_sha256"]
    for name, decision in choices.items():
        assert outputs["choices"][name]["candidate"] == decision["candidate"]
        if name in ("registered", "lighter_mass"):
            assert "ak80" in decision["candidate"]
        else:
            assert decision["candidate"] is outputs["choices"][name]["score"] is None
    data["observations"]["bayonet_socket"] = {}
    with pytest.raises(ValueError, match="development families"):
        study.select_from_development(data)


def test_order_release_separation_and_blocking():
    d = json.loads(study.ARCHIVE.read_bytes())
    task = d["task"]
    assert task["goals_m"] == [[.448, .172, .034], [.457, .183, .026]]
    assert task["task_sha256"] not in d["prior_family_hashes"].values()
    cases = task["cases"]
    assert len({c["start_sha256"] for c in cases.values()}) == 2
    records, count = history.selector.summarize(task)
    assert count == d["unique_executions"]
    for choice in d["choices"].values():
        if choice["candidate"]:
            assert choice["score"] == history.score(records[choice["candidate"]], choice["budgets"], 2)
    for case in cases.values():
        first, second = case["modes"]["adapted"]["legs"]
        assert [first["deadline_s"], second["deadline_s"]] == [.5, 1.]
        assert study.source.digest(first["start"]) == case["identity"]["start_sha256"]
        if first["status"] == "passed":
            final = first["outcome"]["run"]["trace"][-1]
            assert second["start"] == {key: final[key] for key in study.rail.STATE}
        else:
            assert second["status"] == "blocked" and second["outcome"] is None
        for leg in (first, second):
            out = leg["outcome"]
            if out and out.get("decision"):
                assert min(out["training_separation"].values()) >= .004
