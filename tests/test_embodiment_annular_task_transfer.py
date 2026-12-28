import pytest

from projects.manipulator import embodiment_annular_task_transfer as study


def test_duplicate_and_reordered_points_do_not_imply_same_sequence():
    pts = [[j, 0, 0] for j in range(5)]
    assert study.overlap(pts,pts)["matching_directed_index_prefix_segments"] == 4
    changed = [pts[i] for i in (0,1,3,2,4)]
    audit = study.overlap(pts,changed)
    assert len(audit["shared_boundary_index_pairs"]) == 5
    assert audit["matching_directed_index_prefix_segments"] == 1


def test_derived_task_shares_only_station_and_withholds_outcomes():
    report = study.report()
    plan = report["registration"]
    assert report["registration_sha256"] == study.data.w.io.digest(plan)
    assert report["geometry_overlap"]["shared_boundary_index_pairs"] == [[0,0]]
    assert report["geometry_overlap"]["matching_directed_index_prefix_segments"] == 0
    assert sum(map(sum,plan["phase_ticks"])) == 192
    assert report["archived"]["episodes"] == 8
    assert report["archived"]["fixed_full_bias_selection"] == "0.002"
    assert report["proposed"]["episode_count"] == 0
    assert report["proposed"]["physical_pass"] is None
    assert report["proposed"]["selected_sensor_step_nm"] is None


def test_invalid_coordinates_rejected():
    with pytest.raises(ValueError):
        study.overlap([[0,0,0]]*5, [[0,0,float("nan")]]*5)
