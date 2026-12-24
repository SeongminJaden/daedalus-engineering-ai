from collections import Counter
from copy import deepcopy
import hashlib
import json

import pytest
from core.assembly import forward_kinematics
from projects.manipulator import embodiment_joint_demo_servo_stock as stock


@pytest.fixture(scope="module")
def result():
    return stock.audit()


def test_counts_rejections_and_reproduction(result):
    raw = (json.dumps(result, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()
    assert hashlib.sha256(raw).hexdigest() == "c330055c44afb3f1fcc8921d16d31fc07deedfc8062055cb03c88033d4c28631"
    assert len(result["cases"]) == 3
    for case in result["cases"]:
        rows = case["rows"]
        assert len(rows) == 5 and rows[4]["stock_pairs"] is None
        assert rows[4]["rejected_joints"] == ["j3_elbow"] and rows[4]["achieved_q_rad"] is None
        assert rows[3]["achieved_q_rad"] != rows[3]["command_q_rad"]
        for row in rows[:4]:
            assert len({tuple(p["pair"]) for p in row["stock_pairs"]}) == 15
            counts = Counter((p["adjacent"], p["status"]) for p in row["stock_pairs"])
            assert counts == {(False,"positive_gap"):10, (True,"positive_gap"):2,
                              (True,"touch_or_unresolved"):2, (True,"positive_material_overlap"):1}


def test_independent_distance_on_final_nominal_pose(result):
    case = result["cases"][1]
    row = case["rows"][3]
    arm = stock.build_arm()
    pose = forward_kinematics(arm, row["achieved_q_rad"])
    kernel = stock.geometry.cad.require_kernel()
    solids = []
    for name in ("base_column", "forearm"):
        link = arm.link(name)
        section = link.genome.section
        solid = stock.geometry.cad.build_solid(link.length_m, section.outer_width_m, section.outer_height_m,
                                               section.wall_thickness_m, kernel, link_frame=True)
        solids.append(stock.geometry.cad._place(solid, pose.link_transforms[name], kernel))
    pair, = [p for p in row["stock_pairs"] if p["pair"] == ["base_column", "forearm"]]
    assert solids[0].distance_to(solids[1]) == pytest.approx(pair["distance_mm"], abs=1e-8)


def test_wrong_report_and_altered_saved_pose_fail_before_cad(tmp_path, monkeypatch):
    def forbidden():
        pytest.fail("CAD evaluated unverified input")
    monkeypatch.setattr(stock.geometry.cad, "require_kernel", forbidden)
    bad = tmp_path / "bad.json"
    bad.write_text("{}")
    with pytest.raises(ValueError, match="report hash"):
        stock.load_projection(bad)
    saved = deepcopy(stock.SAVED)
    saved["cases"]["nominal"]["rows"][1][2][0] += .001
    with pytest.raises(ValueError, match="projection hash"):
        stock.audit(saved)
