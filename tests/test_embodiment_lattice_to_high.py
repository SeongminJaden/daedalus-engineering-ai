import copy
import pytest
from projects.manipulator import embodiment_lattice_to_high as study


def test_reversed_actual_handoff(monkeypatch):
    def unexpected(*args):
        pytest.fail("An abstained successor attempted a simulation")
    monkeypatch.setattr(study.relay.socket, "execute", unexpected)
    report = study.audit()
    assert report["protocol_sha256"] == study.io.digest(report["protocol"])
    assert report["protocol"]["goals_m"] == [[.475,.220,.020],[.450,.195,.095]]
    first = study.io.pinned(study.strata.CONTROL)
    assert report["new_plant_runs"] == 0 and len(report["rows"]) == 2
    for r, source in zip(report["rows"],first["rows"],strict=True):
        assert r["eligible"] and r["training_delta_gap_m"] > .032
        run = source["executions"][source["policies"]["combined"]["execution"]]["run"]
        assert r["state"] == {k:run["trace"][-1][k] for k in study.forward.FIELDS}
        assert r["successor"]["start"]["release_sha256"] == study.io.digest(r["state"])
        for label, branch in r["branches"].items():
            assert branch["first"]["passed"] and branch["first"]["trace"] == run["trace_sha256"]
            assert branch["second_status"] == "abstained" and branch["second"]["passed"] is None
            assert branch["second"]["trace"] is None and branch["second"]["measured"] is None
            assert r["successor"]["policies"][label]["action"]["margin_m"] > .005
            assert not branch["route_passed"] and not branch["forward_route_passed"]


def test_missing_predecessor_denies_paired_release():
    source = study.io.pinned(study.strata.CONTROL)
    row = copy.deepcopy(source["rows"][0])
    run = row["executions"][row["policies"]["frozen"]["execution"]]["run"]
    initial = {k:run["trace"][0][k] for k in study.forward.FIELDS}
    row["policies"]["combined"] = dict(action={"command_m":None},execution=None,physical_passed=None,status="abstained")
    with pytest.raises(ValueError,match="common authorized"):
        study.shared_release(row,source["registration"],initial)
