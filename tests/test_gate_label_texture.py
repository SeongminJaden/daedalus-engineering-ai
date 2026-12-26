from scripts import review_gate_label_texture as texture


def test_texture_and_uv_failures_are_distinct():
    a = texture.measure(texture.gate.source_blob())
    blank = texture.measure(texture.blank_control())
    uv = texture.measure(texture.shifted_uv_control())
    assert a["passes"] and a["changed_pixels"] == 0
    assert not blank["passes"] and blank["uv_pairs_unchanged"] and blank["max_patch_mae"] > 12
    assert not uv["passes"] and not uv["uv_pairs_unchanged"] and uv["changed_pixels"] == 0


def test_missing_or_invalid_texture_is_unresolved():
    result = texture.measure(b"invalid")
    assert result["status"] == "unresolved" and not result["passes"]
