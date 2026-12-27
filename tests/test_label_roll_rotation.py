import pytest
from scripts.prepare_animated_slide import encode, parse
from scripts import prepare_label_roll_rotation as rotation


@pytest.fixture(scope="module")
def blob():
    return rotation.build()


def test_rotation_has_distinct_provenance_and_clock(blob):
    result = rotation.report(blob)
    assert result["candidate_sha256"] != result["source_sha256"]
    assert result["angle_deg"] == 90 and result["times_s"][-1] == 2
    assert result["final_vertex_displacement_m"] > .08
    assert not result["archived_exact_matches"]
    assert not result["live_job_list_verified"]


def test_reject_changed_rotation_target(blob):
    doc, data = parse(blob)
    doc["animations"][0]["channels"][-1]["target"]["node"] = 0
    with pytest.raises(ValueError, match="different node"):
        rotation.report(encode(doc,data))
