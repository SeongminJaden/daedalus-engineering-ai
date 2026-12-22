import json
import numpy as np
import pytest
from projects.manipulator import embodiment_arch_cap_grid as grid


def test_grid_and_pinned_control_hashes():
    data=json.loads((grid.active.prior.previous.adapter.ROOT/"embodiment-arch-cap-grid-v1.json").read_text())
    src=grid.active.prior.base.retime.policy.segments.load(*grid.SOURCE)
    cases=data["cases"]
    assert [c["cap_nm"] for c in cases]==[3.,3.1,3.2,3.3,10.]
    assert cases[0]["run_sha256"]==src["run_sha256"] and cases[-1]["run_sha256"]==src["baseline"]["run_sha256"]
    base=cases[-1]["run"]
    for c in cases:
        run=c["run"]
        assert c["run_sha256"]==grid.active.middle.digest(run)
        assert run["commands"][0]["requested_nm"]==base["commands"][0]["requested_nm"]
        assert [s["time_s"] for s in run["sites"]]==[s["time_s"] for s in base["sites"]]
        assert [cmd["time_s"] for cmd in run["commands"]]==[cmd["time_s"] for cmd in base["commands"]]
        for cmd in run["commands"]:
            np.testing.assert_array_equal(cmd["applied_nm"],np.clip(cmd["requested_nm"],-c["cap_nm"],c["cap_nm"]))
        if c["source"]=="new":
            assert run["commands"][1]["requested_nm"]!=base["commands"][1]["requested_nm"]


def test_reject_unregistered_replay():
    with pytest.raises(ValueError,match="cap"):
        grid.simulate((None,0.,3.4,"invalid"))
