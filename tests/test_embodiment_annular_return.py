import pytest

from projects.manipulator import embodiment_annular_return as study


def load():
    arc = study.io.read(study.io.ROOT, *study.ARC)
    station = study.io.read(study.io.ROOT, *study.arc.SOURCE)
    arm = "125.462_mm"
    return arc["cases"][arm], station["cases"][arm]["station_release"]


def test_uses_all_achieved_joint_state_and_reference():
    case, release = load()
    state = study.start_state(case, release)
    assert state != release
    assert any(abs(v)>0 for v in state["qd_rad_s"])
    assert state == {k:case["segments"][-1]["run"]["trace"][-1][k] for k in release}


@pytest.mark.parametrize("change", ["gate", "speed", "release"])
def test_block_on_failed_or_reset_predecessor(change):
    case, release = load()
    if change == "gate":
        case["segments"][1]["checks"]["stock"] = False
    elif change == "speed":
        case["terminal_state"]["qd_rad_s"] = [0.]*6
    else:
        release["reference_q_rad"][0] += .01
    with pytest.raises(ValueError):
        study.start_state(case, release)
