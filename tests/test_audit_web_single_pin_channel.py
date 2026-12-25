import pytest

from scripts import audit_web_single_pin_channel as study
from scripts.prepare_animated_slide import parse
from scripts.prepare_complex_workcell_motion import TRACKS, build


def test_each_channel_loss_is_identified_without_changing_other_pin():
    result = study.audit()
    assert all(r["max_error_mm"] == 0 for r in result["controls"]["identity"]["tracks"].values())
    for dropped in TRACKS:
        control = result["controls"]["drop_" + dropped]
        for name, track in control["tracks"].items():
            if name == dropped:
                assert track["status"] == "static_without_channel"
                assert track["max_error_mm"] == pytest.approx(30, abs=.001)
            else:
                assert track["status"] == "channel_present"
                assert track["max_error_mm"] == 0
        assert control["timing"]["overlap_s"] == 0


def test_drop_preserves_binary_and_rejects_unknown_name():
    source, _ = build()
    changed = study.drop_channel(source, next(iter(TRACKS)))
    assert parse(source)[1] == parse(changed)[1]
    with pytest.raises(ValueError):
        study.drop_channel(source, "missing")


def test_saved_control_matches_regeneration():
    import json
    from pathlib import Path

    path = Path(__file__).resolve().parents[1] / "docs/physical_ai/web-single-pin-channel-control-v1.json"
    assert json.loads(path.read_text()) == study.audit()
