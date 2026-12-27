import copy

import pytest

from projects.manipulator import embodiment_wall_coverage_update as study


def sources():
    return [study.lower.io.pinned(ref) for ref in (study.PRIOR, study.RELAY)]


def test_added_cell_updates_coverage_without_promoting_unknowns():
    prior, relay = sources()
    snapshot = copy.deepcopy(prior)
    decisions = study.update(prior, relay)
    assert prior == snapshot
    for ctx, reqs in decisions.items():
        row = reqs["lower_at_every_cell"]["designs"]["3.60"]
        assert (row["observed"], row["required"]) == (6, 8)
        samples = {r["cell"]: r for r in row["samples"]}
        assert samples["original_relay"]["task_trace"] == relay["result"]["assessment"]["trace_sha256"]
        assert samples["yaw_indicator"]["status"] == samples["yaw_relay"]["status"] == "unknown"
        assert row["status"] == ("unknown" if ctx == "registered" else "ineligible")
    assert decisions["registered"]["lower_at_every_cell"]["selected"] is None
    assert decisions["registered"]["both_at_every_cell"]["designs"]["3.60"]["observed"] == 6


def test_reject_mismatched_or_modified_evidence():
    prior, relay = sources()
    for field in ("release", "trace"):
        altered = copy.deepcopy(relay)
        if field == "release":
            altered["result"]["start"]["release_sha256"] = "wrong"
        else:
            altered["result"]["run"]["trace"][-1]["error_m"] += .001
        with pytest.raises(ValueError):
            study.update(prior, altered)
