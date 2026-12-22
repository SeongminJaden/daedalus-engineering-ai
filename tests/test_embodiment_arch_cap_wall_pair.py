import json
import numpy as np
import pytest
from projects.manipulator import embodiment_arch_cap_wall_pair as pair


def test_archived_control_identity_and_applied_clamp():
    a=pair.active
    d=json.loads((a.prior.previous.adapter.ROOT/"embodiment-arch-cap-wall-pair-v1.json").read_text())
    load=a.prior.base.retime.policy.segments.load
    ref=load(*a.dyn.SOURCE)
    c,=(r for r in ref["runs"] if r["record_id"]==d["record_id"] and r["shape"]=="50x70x2" and r["policy"]=="clone")
    thick=load(*pair.grid.SOURCE)
    old,thin,original=d["cases"]
    assert old["run_sha256"]==c["feedback_sha256"] and original["run_sha256"]==thick["run_sha256"]
    assert thin["design_sha256"]==c["design_sha256"] and thin["run_sha256"]==pair.digest(d["new_run"])
    new=d["new_run"]["commands"]
    assert [s["time_s"] for s in new]==[s["time_s"] for s in c["run"]["commands"]]
    for s in new:
        np.testing.assert_array_equal(s["applied_nm"],np.clip(s["requested_nm"],-3,3))


def test_alternate_shape_not_accepted():
    a=pair.active
    load=a.prior.base.retime.policy.segments.load
    src=load(*pair.grid.SOURCE)
    orig=load(*a.dyn.SOURCE)
    r,=(r for r in orig["references"] if r["record_id"]==src["record_id"])
    wrong,=(c for c in orig["runs"] if c["record_id"]==r["record_id"] and c["policy"]=="clone" and c["shape"]=="40x80x2")
    with pytest.raises(ValueError,match="Unmatched"):
        pair.verify(a.prior.arms()[1],wrong,r,src)
