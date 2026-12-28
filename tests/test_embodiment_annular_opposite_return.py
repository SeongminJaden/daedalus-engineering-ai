import pytest

from projects.manipulator import embodiment_annular_opposite_return as study


@pytest.mark.parametrize("mutation", [None, "handoff", "reference", "duty", "gate", "terminal"])
def test_admission_uses_achieved_state_trace_and_motor_duty(mutation):
    io = study.w.io
    index, first = [io.read(io.ROOT,*ref) for ref in (study.SOURCE,study.outward.SOURCE)]
    if mutation == "handoff":
        index["suffix"][1]["predecessor_trace_sha256"] = "bad"
    elif mutation == "reference":
        index["suffix"][2]["target_q_rad"][1] += .0001
    elif mutation == "duty":
        index["full_index_rms_nm"][1] += .01
    elif mutation == "gate":
        index["suffix"][1]["checks"]["torque_budget"] = False
    elif mutation == "terminal":
        index["eligible_handoff"]["qd_rad_s"][0] += .001
    if mutation:
        with pytest.raises(ValueError):
            study.prefix(index,first)
    else:
        state,runs = study.prefix(index,first)
        assert len(runs)==4
        assert state==index["achieved_terminal"]
        assert state!=first["start"]


def test_failed_index_blocks_return():
    assert study.prefix({"passed":False},None)==(None,[])
