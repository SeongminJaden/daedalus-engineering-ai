import json
import os
import pytest
from projects.manipulator import embodiment_arch_middle_refinement as refine


def test_two_new_runs_and_identical_40hz_times():
    path=refine.prior.previous.adapter.ROOT/"embodiment-arch-middle-refinement-v1.json"
    data=json.loads(path.read_text())
    parent=refine.prior.base.retime.policy.segments.load(*refine.SOURCE)
    assert data["sources"][refine.SOURCE[0]]==refine.SOURCE[1]
    assert len(data["cases"])==2
    for c in data["cases"]:
        r=c["run"]
        assert refine.middle.digest(r)==c["run_sha256"]
        g,=(g for g in parent["groups"] if g["adapted"]==c["adapted"])
        assert c["baseline"]==g["cases"][1]
        assert r["plant_hz"]==1600 and r["failure"] is None
        assert [cmd["time_s"] for cmd in r["commands"]]==refine.prior.base.command_times(3*data["segment_s"])
        assert len(c["effort"]["joints"])==6
        assert [s["passes"] for s in r["sites"]]==[s["passes"] for s in c["baseline"]["sites"]]
        assert c["max_elbow_residual_nm"]<1e-8


def test_reject_changed_parent_motion():
    load=refine.prior.base.retime.policy.segments.load
    parent=load(*refine.SOURCE)
    refs=load(*refine.middle.SOURCE)
    g=parent["groups"][0]
    trial=refine.middle.paired(refs["cases"],g["adapted"])[1]["path"]
    trial["rows"][1]["retained_q_rad"][0]+=.001
    with pytest.raises(ValueError,match="knots"):
        refine.evaluate((g,trial,parent["segment_s"]))


@pytest.mark.skipif(os.getenv("DAEDALUS_VERIFY_ARCH_REPLAY")!="1",reason="Full numerical archive regeneration")
def test_exact_regeneration():
    path=refine.prior.previous.adapter.ROOT/"embodiment-arch-middle-refinement-v1.json"
    assert refine.study()==json.loads(path.read_text())
