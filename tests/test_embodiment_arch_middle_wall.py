import json
import pytest
from projects.manipulator import embodiment_arch_middle_wall as wall


def test_reproduce_full_archive():
    saved=json.loads((wall.prior.previous.adapter.ROOT/"embodiment-arch-middle-wall-v1.json").read_text())
    assert wall.study()==saved
    for group in saved["groups"]:
        rows=group["cases"]
        assert [r["wall_mm"] for r in rows]==[2,3,4]
        assert len({r["design_sha256"] for r in rows})==3
        assert rows[1]["run_sha256"]==wall.digest(group["middle_wall_run"])
        assert all(len(r["effort"]["joints"])==6 for r in rows)


def test_unpaired_knots_or_missing_control_rejected():
    cases=wall.prior.base.retime.policy.segments.load(*wall.SOURCE)["cases"]
    with pytest.raises(ValueError):
        wall.paired(cases[:1],False)
    cases[0]["path"]["rows"][1]["retained_q_rad"][0]+=.001
    cases[0]["path_sha256"]=wall.digest(cases[0]["path"])
    with pytest.raises(ValueError,match="reference mismatch"):
        wall.paired(cases,False)
