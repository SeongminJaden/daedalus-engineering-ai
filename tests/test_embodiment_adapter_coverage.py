import json

from projects.manipulator import embodiment_adapter_coverage as study


def test_grid_coverage_and_archive():
    result = study.audit()
    assert sum(result["counts"].values()) == len(study.GRID_MM)**3 - 1
    assert result["counts"]["added"] > 0
    assert all(r["frozen_branch"] == r["adapted_branch"] for r in result["rows"]
               if r["outcome"] == "preserved")
    assert json.loads(json.dumps(result)) == json.loads(study.ARCHIVE.read_bytes())


def test_added_support_is_only_fallback():
    result = study.audit()
    for row in result["rows"]:
        if row["outcome"] == "added":
            assert row["frozen_branch"] is None
            assert row["adapted_branch"] == "rotated_cube_fit" or row["adapted_branch"] == "cube_teacher_fit"
