import pytest
from projects.manipulator import embodiment_annular_opposite_index as study


@pytest.mark.parametrize("mutation", ["state","trace","rms","check",None])
def test_qualify_pinned_actual_handoff(mutation):
    c = study.w.io.read(study.w.io.ROOT,*study.SOURCE)
    if mutation == "state":
        c["eligible_handoff"]["qd_rad_s"][0] += .001
    if mutation == "trace":
        c["run"]["trace"][-1]["q_rad"][0] += .001
    if mutation == "rms":
        c["phase_rms_nm"][1] += .001
    if mutation == "check":
        c["checks"]["stock"] = False
    if mutation:
        with pytest.raises(ValueError):
            study.qualified(c)
    else:
        assert study.qualified(c) == c["achieved_terminal"]


def test_honest_arc_failure_withholds_successor():
    c = study.w.io.read(study.w.io.ROOT,*study.SOURCE)
    c["sampled_path"]["max_arc_distance_m"] = c["arc_cap_m"] * 2
    c["passed"] = c["checks"]["sampled_arc"] = False
    c["eligible_handoff"] = None
    assert study.qualified(c) is None
