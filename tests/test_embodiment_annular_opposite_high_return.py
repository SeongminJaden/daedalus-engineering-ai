import pytest
from projects.manipulator import embodiment_annular_opposite_high_return as study


@pytest.mark.parametrize("change",[None,"state","reference","arc","duty","order"])
def test_verify_outward_commands_and_actual_state(change):
    out=study.w.io.read(study.w.io.ROOT,*study.SOURCE)
    if change=="state":
        out["eligible_handoff"]["qd_rad_s"][0]+=.001
    elif change=="reference":
        out["segments"][2]["control_reference_sha256"]="bad"
    elif change=="arc":
        out["segments"][1]["sampled_path"]["max_arc_distance_m"]=1.
    elif change=="duty":
        out["full_index_rms_nm"][1]+=.001
    elif change=="order":
        out["segments"].reverse()
    if change:
        with pytest.raises(ValueError):
            study.prefix(out)
    else:
        state,runs=study.prefix(out)
        assert state==out["achieved_terminal"]
        assert sum(map(study.repeat.commands,runs))==64


def test_failed_outward_blocks_return():
    assert study.prefix({"passed":False})==(None,[])
