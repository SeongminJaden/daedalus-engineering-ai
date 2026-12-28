import pytest

from projects.manipulator import embodiment_annular_tare_return as study


def inputs():
    route,res,back=[study.io.read(study.io.ROOT,*r) for r in (study.SOURCE,study.route.SOURCE,study.accounting.RETURN)]
    return route,res,back["cases"]["145.462_mm"]["station_release"]


def test_failed_index_withholds_return():
    assert study.qualified_start({"full_index_pass":False},None,None,None) is None


def test_distinct_terminal_states_have_no_reset_or_transplant():
    route,res,station=inputs()
    a,b=route["estimates_nm"]
    start=study.qualified_start(route["cases"][a],res["executions"][a],station,route["reference_sha256"])
    assert start==route["cases"][a]["terminal"] and start!=route["cases"][b]["terminal"]
    assert start["qd_rad_s"]!=station["qd_rad_s"]
    with pytest.raises(ValueError):
        study.qualified_start(route["cases"][a],res["executions"][b],station,route["reference_sha256"])


def test_claimed_success_cannot_hide_failed_arc():
    route,res,station=inputs()
    key=route["estimates_nm"][0]
    candidate=route["cases"][key]
    candidate["suffix"][-1]["sampled_arc_pass"]=False
    with pytest.raises(ValueError,match="gates"):
        study.qualified_start(candidate,res["executions"][key],station,route["reference_sha256"])
