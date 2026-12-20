import json
import numpy as np
import pytest

from projects.manipulator import embodiment_riser_bracket as model


def test_contact_with_partial_rim_support_is_retained():
    geom=dict(flange_half_yz=np.array([.02,.02]),flange_wall=.004,tool_center_yz=np.array([.02,0]),
              tool_half_yz=np.array([.123,.013]),gap=.022)
    partial=model.contact(.022,.016,geom)
    assert partial["flange_rim_overlap_area_m2"]==pytest.approx(14e-6)
    assert not partial["both_full_faces_contact"]
    assert model.contact(.022,.018,geom)["both_full_faces_contact"]
    assert model.contact(.020,.018,geom)["tool_status"]=="gap"
    assert model.contact(.024,.018,geom)["tool_status"]=="interference"
    assert model.contact(.022,0.,geom)["flange_rim_overlap_area_m2"]==0.


def test_frozen_interpolated_compound_and_controls():
    fb=model.sphere.sampled.feedback
    root=fb.runner.fixture.ROOT
    d=json.loads((root/"embodiment-riser-bracket-v1.json").read_bytes())
    parent=fb.runner.fixture.load(model.PARENT,model.PARENT_SHA)
    assert d["pose_sha256"]==parent["pose_sha256"] and d["interval_count"]==768
    tool,=(c for c in parent["cases"] if c["rotation_tool_z_deg"]==90.)
    for c in d["cases"]:
        assert len(c["bracket_non_mounting"])==5 and model.sphere.MOUNT not in c["bracket_non_mounting"]
        bound=min(r["lower_m"] for r in c["bracket_non_mounting"].values())
        assert c["compound_non_mounting_lower_m"]==min(bound,tool["non_mounting"][tool["limiting_link"]]["minimum_interval_bound_m"])
        assert (c["name"]=="nominal")==c["passes_geometry"]
    nominal=d["cases"][0]
    for field in ("flange_rim_overlap_area_m2","tool_projected_overlap_area_m2","footprint_area_m2"):
        assert nominal[field]==pytest.approx(28e-6)
