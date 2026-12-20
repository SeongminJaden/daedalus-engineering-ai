from copy import deepcopy
import json

import pytest
from projects.manipulator import embodiment_wall_profile_matrix as s


def test_failed_or_missing_cell_cannot_certify_matrix():
    control = s.prior.ref.frozen("embodiment-wall-lower-endpoint-v1.json", s.prior.CONTROL_SHA)
    original = s.prior.ref.frozen("embodiment-wall-profile-station-v1.json", s.STATION_SHA)["cases"][0]["trial"]
    cases = [(t, w, deepcopy(original)) for t, w in s.CELLS]
    cases[-1][2]["rigid"]["completed"] = False
    cases[-1][2]["joint_pass"] = False
    result = s.summarize(cases, control)
    assert len(result["cells"]) == 4 and not result["all_four_pass"]
    assert all(v is None for v in result["worst_margins"].values())
    with pytest.raises(ValueError):
        s.summarize(cases[:-1], control)


def test_frozen_matrix_and_worst_witnesses():
    d = json.loads((s.prior.ref.ROOT/"embodiment-wall-profile-matrix-v1.json").read_bytes())
    previous = s.prior.ref.frozen("embodiment-wall-profile-station-v1.json", s.STATION_SHA)
    control = s.prior.ref.frozen("embodiment-wall-lower-endpoint-v1.json", s.prior.CONTROL_SHA)
    assert d["upper_station02_common_prefix_and_fit_verified"] and len(d["cases"]) == 2
    for profile, old in zip(d["cases"], previous["cases"], strict=True):
        assert profile["fractions"] == old["fractions"]
        trial = profile["new_trial"]
        assert trial["sample_count"] == 768 and trial["run"]["width_height_wall_mm"] == [80,100,5.98]
        rows = profile["cells"]
        assert [(r["task_id"],r["wall_mm"]) for r in rows] == s.CELLS
        assert rows[-1]["verdict"] == s.prior.verdict(trial, control)
        assert rows[-2]["verdict"] == old["verdict"]
        assert profile["all_four_pass"] == all(r["verdict"]["all_pass"] for r in rows)
        for key, witness in profile["worst_margins"].items():
            r, = (r for r in rows if (r["task_id"],r["wall_mm"]) == (witness["task_id"],witness["wall_mm"]))
            assert witness["value"] == r[key] == min(row[key] for row in rows)
