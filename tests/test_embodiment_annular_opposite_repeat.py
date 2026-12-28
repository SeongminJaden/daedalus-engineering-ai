import pytest

from projects.manipulator import embodiment_annular_opposite_repeat as study


@pytest.mark.parametrize("change",[None,"state","gate","duty","trace"])
def test_verified_128_command_prefix(change):
    ret,index,first=[study.w.io.read(study.w.io.ROOT,*pin) for pin in
                     (study.SOURCE,study.returning.SOURCE,study.returning.outward.SOURCE)]
    if change=="state":
        ret["eligible_handoff"]=first["start"]
    if change=="gate":
        del ret["checks"]["stock"]
    if change=="duty":
        ret["four_second_rms_nm"][1]+=1e-4
    if change=="trace":
        ret["run"]["trace"][0]["qd_rad_s"][0]+=1e-4
    if change:
        with pytest.raises(ValueError):
            study.return_handoff(ret,index,first)
    else:
        state,runs=study.return_handoff(ret,index,first)
        assert state==ret["achieved_terminal"] and state!=first["start"]
        assert sum(map(study.commands,runs))==128


def test_missing_nonterminal_command_rejected():
    with pytest.raises(ValueError):
        study.commands(dict(trace=[dict(tick=0,command=None),dict(tick=1,command=None)]))


def test_failed_predecessor_withheld():
    assert study.return_handoff({"status":"failed"},{"passed":False},None)==(None,[])
