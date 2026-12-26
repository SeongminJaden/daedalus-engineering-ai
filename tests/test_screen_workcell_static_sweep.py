import pytest

from scripts.screen_workcell_static_sweep import assess, compare, overlap_intervals
from scripts.prepare_complex_workcell_motion import build


def test_sweep_detects_interior_zero_and_prunes_distant_obstacles():
    box = [[0, 0, 0], [1, 1, 1]]
    fixed = {"middle": [[2, 0, 0], [3, 1, 1]], "far": [[20, 0, 0], [21, 1, 1]]}
    track = ("linear", [0, 1], [[0, 0, 0], [4, 0, 0]])
    row = assess({"pin": box}, fixed, {"pin": track})["pin"]
    assert row["minimum_gap_mm"] == 0
    assert row["time_s"] == pytest.approx(.25)
    assert row["zero_bound_intervals_s"]["middle"][0] == pytest.approx([.25, .75])
    assert row["tested_pairs"] == 1


def test_missing_correspondence_is_unresolved():
    row = assess({"pin": [[0, 0, 0], [1, 1, 1]]},
                 {"fixed": [[2, 0, 0], [3, 1, 1]]}, {"pin": None})
    assert row["pin"]["status"] == "unresolved"


def test_registered_source_matches_and_frozen_is_distinct():
    source, frozen = build()
    same, static = compare(source), compare(frozen)
    assert same["source"] == same["candidate"]
    assert all(r["status"] == "bounded_model" for r in same["source"].values())
    for name, row in same["candidate"].items():
        assert row["minimum_gap_mm"] == static["candidate"][name]["minimum_gap_mm"] == 0
        assert len(row["zero_bound_intervals_s"]["rail-0"]) == 2
        assert static["candidate"][name]["zero_bound_intervals_s"]["rail-0"] == [[0., 1.]]
    assert not static["service_provenance_verified"]


def test_overlap_intervals_preserve_disjoint_visits_and_touch():
    box, obstacle = [[0, 0, 0], [1, 1, 1]], [[2, 0, 0], [3, 1, 1]]
    track = ("linear", [0, .5, 1], [[0, 0, 0], [4, 0, 0], [0, 0, 0]])
    assert overlap_intervals(box, obstacle, track)[0] == pytest.approx([.125, .375])
    assert overlap_intervals(box, obstacle, track)[1] == pytest.approx([.625, .875])
