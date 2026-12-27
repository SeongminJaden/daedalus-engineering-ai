from scripts import screen_label_roll_texture_visibility as screen
from scripts import prepare_label_roll_texture_motion as source


def test_source_cues_and_camera_visibility():
    result = screen.audit()
    assert result["source_sha256"] == source.SOURCE_SHA
    assert len(result["probes"]) == screen.COUNT
    assert any(p["cue"] for p in result["probes"])
    assert all(not r["unresolved"] for v in result["views"].values() for r in v["rows"])
    assert all(not r["visible"] for r in result["views"]["overhead"]["rows"])
    slot = result["views"]["along_slot"]["rows"][2]
    oblique = result["views"]["oblique"]["rows"][2]
    assert len(slot["visible_cues"]) > len(oblique["visible_cues"])


def test_visible_cues_are_visible_source_probes():
    result = screen.audit()
    cues = {p["id"] for p in result["probes"] if p["cue"]}
    for view in result["views"].values():
        for row in view["rows"]:
            assert set(row["visible_cues"]) == set(row["visible"]) & cues
