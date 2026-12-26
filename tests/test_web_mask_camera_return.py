from scripts.compare_web_mask_camera import controls, review


def test_identity_and_opaque_controls():
    result = controls()
    identity, opaque = result["identity"], result["opaque"]
    assert identity["status"] == opaque["status"] == "measured"
    assert identity["views"]["side"]["through_mask_to_through_mask"] == 192
    assert opaque["views"]["side"]["through_mask_to_blocked"] == 192
    assert not result["service_result"]


def test_invalid_candidate_stays_unresolved():
    result = review(b"invalid")
    assert result["status"] == "unresolved"
    assert result["views"] == {}
