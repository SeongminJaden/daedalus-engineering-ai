import pytest
from projects.manipulator import embodiment_tcp_noise_control_choice as choice


def test_seed_isolation_and_unknown_evidence():
    prior = choice.io.pinned(choice.study.DEVELOPMENT)
    rows = {"control": prior["noisy"]}
    result = choice.decide(rows, choice.prior.SEED)
    assert (result["selected"], result["failed"], result["unknown"]) == (None, ["control"], ["filtered"])
    with pytest.raises(ValueError, match="seed"):
        choice.decide(rows, choice.study.EVAL_SEED)


def test_selector_prefers_lower_eligible_demand_and_handles_tie():
    def passing(torque):
        return dict(checks=dict.fromkeys(choice.prior.pair.GATES, True), status="passed", peak_requested_nm=torque)
    rows = dict(control=passing(3.6), filtered=passing(3.5))
    assert choice.decide(rows, choice.prior.SEED)["selected"] == "filtered"
    rows["filtered"]["peak_requested_nm"] = 3.6
    assert choice.decide(rows, choice.prior.SEED)["selected"] == "control"
    rows["control"]["checks"]["stock"] = False
    with pytest.raises(ValueError, match="Inconsistent"):
        choice.decide(rows, choice.prior.SEED)


def test_registered_transfer_has_two_observed_physical_failures():
    held = choice.io.pinned(choice.TRANSFER)
    assert held["plan"]["development_seed"] != held["plan"]["evaluation_seed"]
    for mode in choice.MODES:
        row = held["cases"][mode]["summary"]
        assert [key for key, passed in row["checks"].items() if not passed] == ["torque_budget"]
