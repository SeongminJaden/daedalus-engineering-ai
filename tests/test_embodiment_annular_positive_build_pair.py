import pytest
from projects.manipulator import embodiment_annular_positive_build_pair as study


def test_matched_archives_and_limiting_axes():
    d=study.report()
    assert len(d["paired_movements"])==9
    assert all(x["low_trace_sha256"]!=x["high_trace_sha256"] for x in d["paired_movements"])
    assert d["limiting_build"]==dict(requested_nm="low_preload",shoulder_rms_nm="low_preload",
                                      stress_pa="high_preload",displacement_m="high_preload")
    for b in d["builds"].values():
        assert b["commands"]==192 and b["margins"]["requested_nm"]["axis_index"]==1
        assert b["margins"]["requested_nm"]["route_tick"]==12 and b["margins"]["stress_pa"]["route_tick"]==13
        assert all(v["margin"]>0 for v in b["margins"].values())


@pytest.mark.parametrize("issue",["beam_roster","peak","reference"])
def test_rejects_incomplete_or_mismatched_sources(issue):
    low=study.w.io.read(study.w.io.ROOT,*study.directions.SOURCE)
    run=low["segments"][0]["run"]
    if issue=="reference":
        a=dict(phase="return",knot=None,commands=64,reference_sha256="a",trace_sha256="b")
        with pytest.raises(ValueError, match="reference"):
            study.paired_refs([a]*9,[a]*8+[dict(a,reference_sha256="c")])
        return
    if issue=="peak":
        run["peak_requested_nm"]+=.001
    else:
        run["beam"][0]=run["beam"][1]
    with pytest.raises(ValueError):
        study.margins([run],low,low["six_second_rms_nm"])
