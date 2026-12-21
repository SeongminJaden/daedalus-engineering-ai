import json
import numpy as np
import pytest
from projects.manipulator import embodiment_behavior_clone_single_reading as m


def test_frozen_start_and_gravity_correction():
    d=m.study()
    assert d==json.loads((m.fb.bc.ROOT/"embodiment-behavior-clone-single-reading-v1.json").read_text())
    assert d["v_rad_s"]==[0.]*6
    for label,c in d["cases"].items():
        assert c["decision"]["selected_wall_mm"]==int(label)
        assert len(c["corners"])==4 and all(r["selected_wall_mm"]==int(label) for r in c["corners"])
        assert c["unknown_offset_control"]["selected_wall_mm"] is None
        assert np.allclose(np.add(d["holding_torque_nm_by_wall"]["2.5"],c["start_gravity_correction_nm"]),d["holding_torque_nm_by_wall"][label])


def test_continuous_box_boundary_and_abstention():
    d=m.study()
    a={w:np.array(d["holding_torque_nm_by_wall"][str(w)])[1:3] for w in (2,3)}
    offsets=np.array(d["calibrated_offsets_nm"])
    threshold=d["first_ambiguous_total_channel_bound_nm"]
    assert threshold==max(abs(a[3]-a[2]))/2
    raw=(a[2]+a[3])/2+offsets
    assert m.choose(raw,a,offsets,threshold)["status"]=="ambiguous"
    assert m.choose(raw,a,offsets,threshold-1e-6)["status"]=="inconsistent"
    with pytest.raises(ValueError):
        m.choose(raw,a,offsets,-1)
