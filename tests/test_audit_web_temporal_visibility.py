import pytest

from scripts.audit_web_temporal_visibility import compare
from scripts.prepare_web_occlusion_workcell import prepare


def test_omission_changes_elevated_visibility_only_when_screen_blocks():
    _, omitted = prepare()
    report = compare(omitted,times=(0.,.5),views=("elevated",))
    assert report["status"] == "measured"
    first, middle = report["rows"]
    assert sum(first["transitions"].values()) == 25
    assert middle["transitions"]["occluded_to_visible"] == 25
    assert middle["source_visible"] == 0 and middle["supplied_visible"] == 25
    assert first["transitions"] != middle["transitions"]


def test_invalid_time_and_view_rejected():
    with pytest.raises(ValueError,match="times"):
        compare(b"",times=(.5,.5))
    with pytest.raises(ValueError,match="views"):
        compare(b"",views=("unknown",))
