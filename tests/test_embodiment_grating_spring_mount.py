import math
import pytest
from projects.manipulator import embodiment_grating_spring_mount as study


def test_segment_box_checks_interior_projection_and_hollow_walls():
    lo,hi = [0,0,0],[1,1,1]
    assert study.segment_box([-2,.5,.5],[3,.5,.5],lo,hi)==0
    assert study.segment_box([-1,2,2],[2,2,2],lo,hi)==pytest.approx(math.sqrt(2))
    assert study.segment_box([-2,1.5,.5],[1,4.5,.5],lo,hi)==pytest.approx(2.5/math.sqrt(2))
    assert study.segment_box([2,2,2],[2,2,2],lo,hi)==pytest.approx(math.sqrt(3))


def test_shoulder_mapping_and_attachment_coverage():
    d = study.audit()
    ref = study.io.pinned(study.choice.MOTION)
    for row,case in zip(d["rows"],ref["cases"],strict=True):
        assert [s["tick"] for s in row["samples"]] == list(range(0,65,8))
        for s in row["samples"]:
            assert math.dist(s["anchor_world_m"],s["lug_world_m"]) == pytest.approx(case["samples"][s["tick"]]["spring"]["pin_distance_m"])
            assert s["envelope_overlap"] == ["upper_arm"]
            for k,v in (("anchor",.155),("lug",.026)):
                assert s["attachment"][k]["pin_center_to_material_m"] == pytest.approx(v)
        assert row["full_tube_clear"] is False
    assert d["installed_feasibility"] is None
