import json
from pathlib import Path

from projects.manipulator import embodiment_behavior_clone_detour_section_clearance as model


def test_candidates_stages_and_separate_mount_checks():
    p=Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-behavior-clone-detour-section-clearance-v1.json"
    doc=json.loads(p.read_text())
    assert doc==model.study()
    assert len(doc["candidates"])==3
    for candidate in doc["candidates"]:
        assert len(candidate["cases"])==4
        for name,row in candidate["cases"].items():
            assert row["samples"]==doc["original_outer_box"][name]["samples"]
            counts=row["status_counts"]
            for k in ("elbow_interface","wrist_interface"):
                assert sum(counts[k].values())==row["samples"]
            assert row["sampled_nonmount_pass"]==all(set(counts[k])=={"separated"} for k in ("ground","stand","nonadjacent"))
            assert 0<=row["minima"]["elbow_interface"]["tick"]<row["samples"]
