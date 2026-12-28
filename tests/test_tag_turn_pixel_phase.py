from scripts import tag_turn_pixel_phase as study


def test_source_failure_is_excluded():
    rows = study.report()["rows"]
    for r in rows[:-1]:
        assert r["clean_source_frames"] == r["source_frames"] == 144
        assert r["clean_moving_frames"] == 48
        assert r["held_errors_range"][0] > 0
        assert r["clean_key_frames"] == 80
        assert r["clean_key_disagreements"] == 0
    assert rows[-1]["clean_source_frames"] == 0
    assert rows[-1]["held_errors_range"] is None
    assert rows[-1]["clean_key_disagreements"] is None


def test_identical_motion_has_no_phase_penalty():
    blob, camera, pixels = study.payload.inputs()
    a = study.payload.projection(blob, camera)
    assert study.sweep(a, a, pixels, 4)["held_errors_range"] == [0, 0]
