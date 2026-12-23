import json
from pathlib import Path

import numpy as np
import pytest

from projects.manipulator import embodiment_demo_pose_wall_tolerance as study

ARCHIVE = Path(__file__).parents[1] / "docs/physical_ai/embodiment-demo-pose-wall-tolerance-v1.json"


def test_archive_reproduces_and_marks_assumption():
    stored = json.loads(ARCHIVE.read_text())
    assert stored == json.loads(json.dumps(study.run()))
    assert stored["tolerance_is_measured"] is False
    assert stored["nominal_wall_mm"] == 3.5
    assert stored["assumed_absolute_tolerance_mm"] == 0.1
    assert stored["scenarios_wall_mm"] == [3.4, 3.5, 3.6]
    assert len(stored["designs"]) == 2


def test_scenarios_rebuild_design_and_beam_consistently():
    report = json.loads(ARCHIVE.read_text())
    source = study.wall.payload.load(study.wall.base.tracking.PARENT, study.wall.base.tracking.SHA)
    for designs, route in zip(report["designs"], source["cases"], strict=True):
        assert designs["source_joint_records_sha256"] == study.wall.demo._digest(route["records"])
        assert [c["wall_mm"] for c in designs["cases"]] == [3.4, 3.5, 3.6]
        for case in designs["cases"]:
            arm = study.design(designs["change_m"], case["wall_mm"])
            assert study.wall.demo._digest(arm.model_dump(mode="json")) == case["design_sha256"]
            assert case["section"]["section"]["wall_thickness_m"] == pytest.approx(case["wall_mm"] / 1000)
            assert case["section"]["mass_kg"] == pytest.approx(arm.link("forearm").mass_kg(study.wall.base.DENSITY))
            assert all(k["status"] == "accepted" for k in case["knot_checks"])
            for record in case["by_mass_kg"].values():
                assert record["count"] == 3 * study.wall.N


def test_witnesses_replay_at_each_tolerance_endpoint():
    report = json.loads(ARCHIVE.read_text())
    source = study.wall.payload.load(study.wall.base.tracking.PARENT, study.wall.base.tracking.SHA)
    for designs, route in zip(report["designs"], source["cases"], strict=True):
        for case in (designs["cases"][0], designs["cases"][-1]):
            arm = study.design(designs["change_m"], case["wall_mm"])
            for mass_text, record in case["by_mass_kg"].items():
                for metric, witness in record["peaks"].items():
                    i = witness["interval"]
                    left, right = [np.asarray(x["solution"]["q_rad"]) for x in route["records"][i:i + 2]]
                    t0, t1 = [source["knots"][j]["t_s"] for j in (i, i + 1)]
                    q, v, a = study.wall.base.state(left, right, witness["fraction"], t1 - t0)
                    mass = float(mass_text)
                    M, g, bias = study.wall.payload.point_terms(arm, q, v, mass, study.wall.payload.TCP)
                    tau = study.wall.base.inverse_dynamics(arm, q, v, a, study.wall.base.DENSITY) + M @ a + g + bias
                    beam = study.wall.beam.response(arm, study.wall.beam.section(arm), (q, v, a), mass, tau, 2)
                    actual = abs(tau[1]) if metric == "shoulder_abs_nm" else beam[metric]
                    assert actual == pytest.approx(witness[metric], rel=1e-12)
