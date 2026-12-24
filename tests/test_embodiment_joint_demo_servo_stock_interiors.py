from collections import Counter

import numpy as np
import pytest
from core.assembly import forward_kinematics
from projects.manipulator import embodiment_joint_demo_servo_stock_interiors as audit


@pytest.fixture(scope="module")
def report():
    return audit.study()


def test_parent_integrity_and_all_pairs(report):
    assert report["parent_sha256"] == audit.PARENT_SHA
    for case in report["cases"]:
        knots = case["source_knots"]
        interiors = case["interiors"]
        assert len(interiors) == len({r["row_id"] for r in interiors}) == 30
        assert [r["pair_id"] for r in interiors] == [r["pair_id"] for r in report["cases"][0]["interiors"]]
        assert knots[-1]["source_status"] == "rejected_command" and knots[-1]["stock_pairs"] is None
        for i, row in enumerate(interiors):
            k, index = divmod(i, 10)
            left, right = knots[k:k+2]
            assert (row["left_row_id"], row["right_row_id"]) == (left["row_id"], right["row_id"])
            assert row["index"] == index+1 and row["denominator"] == 11
            assert left["time_s"] < row["interpolated_time_s"] < right["time_s"]
            q = np.average([left["achieved_q_rad"], right["achieved_q_rad"]], axis=0, weights=[10-index, index+1])
            np.testing.assert_allclose(row["interpolated_q_rad"], q, rtol=0., atol=6e-17)
            assert row["reused_stationary_knot"] == (k == 0)
            assert len({tuple(p["pair"]) for p in row["stock_pairs"]}) == 15
            assert Counter((p["adjacent"], p["status"]) for p in row["stock_pairs"]) == {
                (False, "positive_gap"): 10, (True, "positive_gap"): 2,
                (True, "touch_or_unresolved"): 2, (True, "positive_material_overlap"): 1}


def test_independent_moving_interval_distance(report):
    case = report["cases"][1]
    row = case["interiors"][24]
    left, right = case["source_knots"][2:4]
    q = (6*np.array(left["achieved_q_rad"]) + 5*np.array(right["achieved_q_rad"]))/11
    arm = audit.parent.build_arm()
    frames = forward_kinematics(arm, q).link_transforms
    cad = audit.parent.geometry.cad
    kernel = cad.require_kernel()
    solids = []
    for name in ("base_column", "forearm"):
        link = arm.link(name)
        s = link.genome.section
        solid = cad.build_solid(link.length_m, s.outer_width_m, s.outer_height_m, s.wall_thickness_m,
                                kernel, link_frame=True)
        solids.append(cad._place(solid, frames[name], kernel))
    measure, = [p for p in row["stock_pairs"] if p["pair"] == ["base_column", "forearm"]]
    assert measure["distance_mm"] == pytest.approx(solids[0].distance_to(solids[1]), abs=1e-8, rel=0.)


def test_tampered_source_refused_before_loading_cad(tmp_path, monkeypatch):
    path = tmp_path / "bad.json"
    path.write_text("{}")
    monkeypatch.setattr(audit.parent.geometry.cad, "require_kernel", lambda: pytest.fail("Unexpected CAD"))
    with pytest.raises(ValueError, match="SHA-256"):
        audit.study(path)
