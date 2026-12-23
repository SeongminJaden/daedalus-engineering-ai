from pathlib import Path
import json
import pytest
pytest.importorskip("build123d")
from projects.manipulator import embodiment_pose_route_stock as m


def test_archive_and_matched_full_pose_knots():
    report=m.study()
    path=Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-pose-route-stock-v1.json"
    assert report==json.loads(path.read_text())
    assert len(report["cases"])==4
    for d in (-.02,0.):
        a,b=[c for c in report["cases"] if c["forearm_change_m"]==d]
        assert a["parent_design_sha256"]==b["parent_design_sha256"] and a["design_sha256"]!=b["design_sha256"]
        assert {a["base_height_mm"],b["base_height_mm"]}=={144.140625,150.}
        assert len(a["knots"])==len(b["knots"])==3
        for x,y in zip(a["knots"],b["knots"]):
            assert x["q_sha256"]==y["q_sha256"] and x["pose_target_id"]==y["pose_target_id"]
            assert len({tuple(p["pair"]) for p in x["pairs"]})==10
            for p,q in zip(x["pairs"],y["pairs"]):
                if "base_column" not in p["pair"]:
                    assert p==q
            for sample in (x,y):
                assert sample["all_separated"]==all(p["status"]=="positive_gap" and p["common_volume_mm3"]==0
                                                     for p in sample["pairs"])
