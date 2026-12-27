from scripts import review_label_roll_texture_visibility as review
from scripts.prepare_animated_slide import parse, encode
from scripts.prepare_label_roll_texture_motion import build, shifted_control


def test_identity_and_uv_shift_preserve_geometry_but_change_cues():
    source = build()
    identity = review.compare(source)
    shifted = review.compare(shifted_control(source))
    assert identity["status"] == shifted["status"] == "compared"
    assert all(row["unresolved"] == row["changed_rgb"] == row["lost_visible_cues"] == 0
               for view in identity["views"].values() for row in view)
    assert any(row["changed_rgb"] > 0 for view in shifted["views"].values() for row in view)
    assert all(row["unresolved"] == 0 for view in shifted["views"].values() for row in view)
    assert shifted["views"]["along_slot"][2]["lost_visible_cues"] == 2
    assert shifted["views"]["along_slot"][2]["candidate_visible_cues"] == 3
    losses = shifted["views"]["along_slot"][2]["losses"]
    assert len(losses) == 2 and all(w["reason"] == "appearance" for w in losses)


def test_frozen_channel_contract_is_unresolved():
    doc, data = parse(build())
    del doc["animations"]
    result = review.compare(encode(doc, data))
    assert result["status"] == "unresolved" and not result["views"]


def test_loss_reasons_remain_separate():
    import numpy as np
    bg = np.array(review.BACKGROUND)
    cue = np.array([255, 0, 0])
    assert review.loss_witness(0, True, False, cue, cue)["reason"] == "visibility"
    assert review.loss_witness(1, True, False, cue, bg)["reason"] == "appearance_and_visibility"
    assert review.loss_witness(2, False, False, cue, bg) is None
