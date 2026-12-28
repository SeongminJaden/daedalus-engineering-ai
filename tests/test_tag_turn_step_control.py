from scripts import tag_turn_step_control as control


def test_only_tag_interpolation_changes():
    tag = control.tag
    original, binary = tag.parse(tag.build())
    blob, report = control.build()
    modified, payload = tag.parse(blob)
    assert binary == payload
    sampler = modified["animations"][0]["samplers"][report["sampler"]]
    assert sampler["interpolation"] == "STEP"
    sampler["interpolation"] = "LINEAR"
    assert modified == original
    assert report["source_sha256"] != report["control_sha256"]
