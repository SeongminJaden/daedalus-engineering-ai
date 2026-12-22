import json
import numpy as np
from projects.manipulator import embodiment_arch_cap_replay as cap


def test_exact_reproduction():
    path=cap.prior.previous.adapter.ROOT/"embodiment-arch-cap-replay-v1.json"
    assert cap.study()==json.loads(path.read_text())


def test_actual_intervention_then_state_dependent_feedback():
    path=cap.prior.previous.adapter.ROOT/"embodiment-arch-cap-replay-v1.json"
    d=json.loads(path.read_text())
    load=cap.prior.base.retime.policy.segments.load
    parent=load(*cap.SOURCE)
    old=next(r for r in parent["results"] if r["policy"]=="clone")["new_run"]["commands"]
    new=d["run"]["commands"]
    i=d["first_clipped_command"]
    assert new[:i]==old[:i] and old[i]["requested_nm"]==new[i]["requested_nm"]
    assert any(a["requested_nm"]!=b["requested_nm"] for a,b in zip(new[i+1:],old[i+1:],strict=True))
    assert [a["time_s"] for a in new]==[b["time_s"] for b in old]
    for a in new:
        np.testing.assert_array_equal(np.clip(a["requested_nm"],-3,3),a["applied_nm"])
