import pytest
from scripts import audit_tag_turn_channel as channel


def test_step_and_identity():
    assert channel.audit(channel.tag.build())["max_midpoint_deg"] < 1e-8
    report = channel.audit(channel.control.build()[0])
    assert report["max_key_deg"] < 1e-8
    assert report["local_rotation_error_deg"][1::2] == pytest.approx([0, 15, 15, 15], abs=1e-5)


def test_missing_pivot_is_not_an_identity():
    doc, raw = channel.tag.parse(channel.tag.build())
    next(n for n in doc["nodes"] if n.get("name") == "tag17-pivot")["name"] = "unknown"
    with pytest.raises(ValueError):
        channel.sample(channel.tag.encode(doc, raw))


def test_step_left_limits_and_continuous_identity():
    report = channel.audit(channel.control.build()[0], edges=True)
    assert report["keys_s"] == [.25, .5, .75, 1.]
    assert report["before_deg"] == pytest.approx([0, 30, 30, 30], abs=1e-5)
    assert max(report["at_deg"]) < 1e-8
    assert max(channel.audit(channel.tag.build(), edges=True)["before_deg"]) < 1e-8
