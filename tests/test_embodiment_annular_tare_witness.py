import pytest

from projects.manipulator import embodiment_annular_tare_witness as study


def run(torque):
    samples = [
        {"tick": i, "command": {"applied_nm": [torque] * 6}}
        for i in range(64)
    ]
    return {"trace": samples + [{"tick": 64, "command": None}]}


def test_signed_tie_and_tampered_reading():
    doc = study.io.read(study.io.ROOT, *study.SOURCE)
    witness, estimate = study.reading(doc)
    assert (witness["tare_counts"], witness["loaded_counts"], estimate) == (-1, 68, 0.345)
    witness["loaded_counts"] += 1
    with pytest.raises(ValueError):
        study.reading(doc)


@pytest.mark.parametrize("fail_return", [True, False])
def test_state_continuity_and_return_rms_gate(fail_return):
    starts = []
    def index(state):
        starts.append(state)
        return {}, state + 1, [run(1)]
    def back(state):
        starts.append(state)
        return {}, state + 1, [run(2 if fail_return else 1)]
    result = study.sequence(10, index, back, 1.5)
    if fail_return:
        assert starts == [10, 11]
        assert result["phases"]["second_index"]["status"] == "blocked_predecessor"
        assert result["terminal"] is None and result["six_second_rms_nm"] is None
    else:
        assert starts == [10, 11, 12]
        assert result["terminal"] == 13 and result["observed_ticks"] == 192
        assert result["six_second_rms_nm"] == [1] * 6


def test_failed_first_index_withholds_return():
    def index(state):
        return {}, None, [run(0)]
    def forbidden(state):
        pytest.fail("advanced after failed index")
    result = study.sequence(1, index, forbidden, 3.2835)
    assert not result["passed"]
    assert result["phases"]["first_index"]["status"] == "failed"
    assert result["observed_ticks"] == 64
