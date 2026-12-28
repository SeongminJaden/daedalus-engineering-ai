import pytest

from projects.manipulator import embodiment_annular_tare_summary as summary


@pytest.fixture
def evidence():
    io = summary.w.io
    parent = io.read(io.ROOT, *summary.fine.SOURCE)
    control = io.read(io.ROOT, *summary.fine.transfer.SOURCE)["result"]["phases"]
    key = ("low_preload", "0.304")
    case = io.read(io.ROOT, "annular-fine-low_preload-0.304.json", summary.PINS[key])
    return case, key, parent, control


def test_trace_reconstructed_success(evidence):
    result = summary.audit(*evidence)
    assert result["passed"] and result["observed_ticks"] == 192
    assert result["six_second_rms_nm"][1] == pytest.approx(3.25779155654)
    assert result["max_sampled_arc_m"] == pytest.approx(.0003959807183)


@pytest.mark.parametrize("mutation", ["handoff", "rms", "gate", "source"])
def test_reject_modified_evidence(evidence, mutation):
    case = evidence[0]
    phase = case["result"]["phases"]["return"]
    if mutation == "handoff":
        phase["start"]["q_rad"][0] += 0.1
    elif mutation == "rms":
        phase["observed_phase_rms_nm"][1] += 0.1
    elif mutation == "gate":
        phase["checks"].pop("unclipped")
    else:
        case["sources"].clear()
    with pytest.raises(ValueError):
        summary.audit(*evidence)


def test_failure_preserves_unexecuted_suffix(evidence):
    case, _, parent, control = evidence
    # Exercise status handling with the actually observed coarser-sensor failure.
    case["result"] = parent["cases"]["0.300"]
    case["estimate_nm"] = "0.300"
    result = summary.audit(case, ("low_preload", "0.300"), parent, control)
    assert not result["passed"] and result["observed_ticks"] == 48
    assert result["six_second_rms_nm"] is None
    assert result["phases"]["return"]["status"] == "blocked_predecessor"


def test_reject_wrong_fourth_digest(tmp_path):
    fourth = tmp_path / "fourth.json"
    fourth.write_bytes(b"{}")
    with pytest.raises(ValueError, match="Changed fourth checkpoint"):
        summary.report(fourth, "0" * 64)
