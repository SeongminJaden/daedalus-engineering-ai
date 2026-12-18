import json

import numpy as np
import pytest

from scripts.workcell_frame_yaw import ROOT
from scripts.workcell_yaw_components import fields, study


def test_direction_and_length_are_separate():
    delta = np.array([[3.,4.],[0.,-2.]])
    d = fields(delta, 0)
    np.testing.assert_allclose(d["local_direction"], [[3.,4.],[0.,-5.]])
    np.testing.assert_allclose(d["local_length"], [[3.,4.],[1.2,1.6]])
    with pytest.raises(ValueError):
        fields(np.zeros((1,2)), 0)


def test_reference_agrees_across_source_controls():
    r = study((ROOT/"complex-workcell-001.glb").read_bytes(), candidate=True)
    assert not r["matches_web_400"]
    for case in r["cases"]:
        assert len({r["reference_index"] in v for v in case["clear_indices"].values()}) == 1


def test_rigid_fields_replay_matched_commands():
    old, new = [json.loads((ROOT/f"workcell-{name}-v1.json").read_bytes())
                for name in ("matched-yaw","yaw-components")]
    for key in ("source_sha256","visual_sha256","collision_sha256","reference_index","diameter_mm"):
        assert old[key] == new[key]
    initial = {i for i,g in enumerate(old["initial_gaps_um"]) if g>0}
    for a,b in zip(old["cases"],new["cases"],strict=True):
        assert a["angle_urad"] == b["angle_urad"]
        clear = b["clear_indices"]
        yaw = (initial-set(a["lost"])) | set(a["gained"])
        assert set(clear["yaw"]) == yaw
        assert set(clear["translation"]) == (yaw-set(a["yaw_only_clear"])) | set(a["translation_only_clear"])
    assert [len(r["clear_indices"]["local_length"]) for r in new["cases"][-2:]] == [23,24]
