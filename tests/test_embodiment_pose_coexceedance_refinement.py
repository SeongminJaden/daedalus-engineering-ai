import json
from pathlib import Path

import numpy as np

from projects.manipulator import embodiment_pose_coexceedance_refinement as study

ARCHIVE = Path(__file__).resolve().parents[1] / "docs/physical_ai/embodiment-pose-coexceedance-refinement-v1.json"


def test_regenerates_exactly_and_only_evaluates_new_points(monkeypatch):
    original = study.response
    calls = []

    def counted(*args):
        calls.append(args[-1])
        return original(*args)

    monkeypatch.setattr(study, "response", counted)
    result = study.study()
    assert len(calls) == 384 and all(j % 2 for j in calls)
    assert ARCHIVE.read_bytes() == (json.dumps(result, indent=2, sort_keys=True) + "\n").encode()


def test_every_original_row_is_preserved():
    result = json.loads(ARCHIVE.read_bytes())
    src = study.wall.payload.load(study.coarse.MID, study.coarse.MID_SHA)
    for case in result["cases"]:
        old, = [c for c in src["cases"] if c["design_sha256"] == case["design_sha256"]]
        assert len(case["samples"]) == 387
        kept = [dict(r, grid_index=r["grid_index"]//2) for r in case["samples"] if r["grid_index"] % 2 == 0]
        assert kept == old["samples"]
        assert study.wall.demo._digest(kept) == case["original_samples_sha256"]
        assert len({(r["interval"], r["grid_index"]) for r in case["samples"]}) == 387
        triple = case["comparison"]["+".join(study.coarse.FIELDS)]
        assert triple["coarse_count"] == (17 if case["wall_mm"] == 3.5 else 9)
        assert triple["fine_count"] == sum(abs(r["shoulder_torque_nm"]) > 3.25 and r["peak_stress_pa"] > 110000
                                           and r["tip_displacement_m"] > 3.5e-7 for r in case["samples"])


def test_new_response_evaluator_recovers_original_control():
    src = study.wall.payload.load(study.coarse.MID, study.coarse.MID_SHA)
    schedule = study.wall.payload.load(study.coarse.parent.SCHEDULE, study.coarse.parent.SCHEDULE_SHA)
    route, = [r for r in schedule["cases"] if r["change_m"] == 0]
    for gauge in (3.5, 4):
        arm = study.wall.section_arm(study.wall.design(0., 4), (50, 70, gauge))
        c, = [c for c in src["cases"] if c["change_m"] == 0 and c["wall_mm"] == gauge]
        q0, q1 = [np.array(r["solution"]["q_rad"]) for r in route["records"][1:3]]
        t0, t1 = [k["t_s"] for k in schedule["knots"][1:3]]
        computed = study.response(arm, c["section"], q0, q1, t0, t1, 1, 42)
        assert dict(computed, grid_index=21) == c["samples"][65+21]
