import json
import pytest
from projects.manipulator import embodiment_riser_attachment as model


def test_gap_overlap_contact_and_inconclusive_are_distinct():
    distances=[.10,.12,.13]
    assert model.summarize(.05,distances,[.001,.001])["status"]=="separated_interpolation"
    assert model.summarize(.10,distances,[.001,.001])["status"]=="sampled_contact_within_guard"
    assert model.summarize(.11,distances,[.001,.001])["status"]=="sampled_overlap"
    assert model.summarize(.0995,distances,[.001,.001])["status"]=="inconclusive_interpolation"
    for radii in ([],[0],[float("nan")],[-1]):
        with pytest.raises(ValueError):
            model.study(radii)


def test_registered_minima_mount_exclusion_and_radius_monotonicity():
    fb=model.sampled.feedback
    root=fb.runner.fixture.ROOT
    d=json.loads((root/"embodiment-riser-attachment-v1.json").read_bytes())
    previous=fb.runner.fixture.load(model.PARENT,model.PARENT_SHA)
    assert d["pose_sha256"]==previous["extended_pose_history_sha256"]
    sample=fb.runner.fixture.load(model.interpolation.PARENT,previous["parent_sha256"])
    assert d["center_tool_m"]==sample["payload_center_tool_m"]
    for c in d["cases"]:
        mount=c["excluded_mount_diagnostic"]
        assert model.MOUNT not in c["by_non_mounting_link"]
        assert len(c["by_non_mounting_link"])==5
        for name,row in {**c["by_non_mounting_link"],model.MOUNT:mount}.items():
            original=sample["point_payload_center_to_link_boxes"][name]["distance_m"]
            assert row["minimum_sampled_gap_m"]<=original-c["radius_mm"]/1000+1e-13
            assert row["lowest_interval_bound_m"]<=row["minimum_sampled_gap_m"]
        assert c["limiting_link"]=="wrist_pitch_body"
    a,b,c,e=d["cases"]
    assert a["excluded_mount_diagnostic"]["status"]=="sampled_contact_within_guard"
    assert b["excluded_mount_diagnostic"]["status"]=="sampled_overlap"
    assert a["non_mounting_all_separated"] and b["non_mounting_all_separated"]
    assert c["by_non_mounting_link"]["wrist_pitch_body"]["status"]=="sampled_contact_within_guard"
    assert e["by_non_mounting_link"]["wrist_pitch_body"]["status"]=="sampled_overlap"
