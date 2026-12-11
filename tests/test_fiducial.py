"""Regression cases for matching detections and measuring ordered corners."""

import json
import subprocess
import sys

import pytest

from core.fiducial import evaluate


def test_identity_rates_use_only_recognized_reference_views():
    source = {name: {"ids": [8]} for name in "abcd"}
    source["e"] = {"ids": []}
    observed = {name: {"ids": ids} for name, ids in
                zip("edcba", ([8], [8, 9], [9], [], [8]))}
    result = evaluate(source, observed, expected_id=8)
    assert result["counts"] == dict(retained=1, missed=1, wrong_id=1, multiple=1,
                                     excluded_source=1)
    assert result["eligible_rate"] == 4 / 5
    assert result["retention_rate"] == 1 / 4
    assert result["views"]["a"]["outcome"] == "retained"
    assert "corner_rms_px" not in result["views"]["a"]


def test_unreadable_source_has_undefined_retention():
    source = {"a": {"ids": [3, 8]}, "b": {"ids": [2]}}
    report = evaluate(source, source, expected_id=8)
    assert report["retention_rate"] is None
    assert report["eligible_views"] == 0


def test_rotation_preserves_center_and_moves_ordered_corners():
    xy = [[0, 0], [2, 0], [2, 2], [0, 2]]
    source = {"a": {"ids": [0], "corners_px": xy}}
    rotated = {"a": {"ids": [0], "corners_px": xy[1:] + xy[:1]}}
    view = evaluate(source, rotated, expected_id=0)["views"]["a"]
    assert view["center_shift_px"] == [0, 0]
    assert view["corner_rms_px"] == pytest.approx(2)


@pytest.mark.parametrize("bad", [{}, {"other": {"ids": [17]}}, {"a": {}},
                                 {"a": {"ids": [True]}},
                                 {"a": {"ids": [17], "corners_px": [[0, float("nan")]] * 4}}])
def test_incomplete_or_invalid_pairs_are_rejected(bad):
    with pytest.raises(ValueError):
        evaluate({"a": {"ids": [17]}}, bad, expected_id=17)


def test_cli_translation(tmp_path):
    files = []
    for name, dx, dy in (("source", 0, 0), ("observed", 3, -4)):
        path = tmp_path / f"{name}.json"
        xy = [[x + dx, y + dy] for x, y in ((0, 0), (1, 0), (1, 1), (0, 1))]
        path.write_text(json.dumps({"near": {"ids": [17], "corners_px": xy}}))
        files.append(path)
    output = subprocess.check_output([sys.executable, "-m", "core.fiducial", *files,
                                      "--expected-id", "17"], timeout=10)
    view = json.loads(output)["views"]["near"]
    assert view["center_shift_px"] == [3, -4]
    assert view["corner_rms_px"] == pytest.approx(5)
