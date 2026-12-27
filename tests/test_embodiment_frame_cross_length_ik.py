import pytest

from projects.manipulator import embodiment_frame_cross_length_ik as study


@pytest.fixture(scope="module")
def result():
    return study.report()


def test_same_commands_and_endpoint_gates(result):
    rows = result["rows"]
    assert len(rows) == 6
    for a, b in zip(rows[:3], rows[3:], strict=True):
        assert a["recipient"] == b["donor"] == "short"
        assert a["donor"] == b["recipient"] == "nominal"
        assert (a["command_m"], a["short_trace_sha256"]) == (b["command_m"], b["short_trace_sha256"])
    for row in rows:
        copied, one, converged = (row["budgets"][str(k)] for k in study.BUDGETS)
        assert .019 < copied["command_error_m"] < .021
        assert .001 < one["command_error_m"] < .002
        assert one["iterations"] == 1 and not one["checks"]["position"]
        assert converged["command_error_m"] <= result["position_tolerance_m"]
        failures = {k for k, passed in converged["checks"].items() if not passed}
        assert failures == ({"mass"} if row["recipient"] == "nominal" else set())
        assert converged["passed"] == (not failures)
        assert study.paths.io.digest(copied["q_rad"]) == row["donor_reference_sha256"]


def test_source_mismatch_refused(monkeypatch):
    pinned = study.paths.io.pinned
    def wrong(source):
        data = pinned(source)
        return dict(data, payload_kg=0) if source == study.SOURCE else data
    monkeypatch.setattr(study.paths.io, "pinned", wrong)
    with pytest.raises(ValueError, match="Unmatched reference"):
        study.report()
