import json
from pathlib import Path

import numpy as np
from projects.manipulator import embodiment_behavior_clone_detour_response as model


def test_all_sample_replay_and_witnesses():
    path=Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-behavior-clone-detour-response-v1.json"
    record=json.loads(path.read_text())
    assert record==model.study()
    for legs in record["cases"].values():
        for leg in legs.values():
            rows=leg["samples"]
            assert len(rows)==100
            for mode,peaks in leg["peak_substeps"].items():
                for metric,i in peaks.items():
                    assert rows[i][mode][metric]==max(r[mode][metric] for r in rows)
                for row in rows:
                    assert row[mode]["peak_stress_pa"]==max(map(abs,row[mode]["corner_stress_pa"]))
                    assert row[mode]["tip_displacement_m"]==np.linalg.norm(row[mode]["tip_local_m"])


def test_gravity_control_matches_static_beam():
    motions=model.fb.dynamics.load(*model.inertia.SOURCE)
    static=model.inertia.replay.structural.beam
    arm=static.section_arm(static.split.model.source.matched.inputs()[-2],(50,70,2))
    q=motions["cases"]["2mm"]["legs"]["outbound"]["samples"][0]["q_rad"]
    control=static.evaluate(arm,q,.25)
    path=Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-behavior-clone-detour-response-v1.json"
    case=json.loads(path.read_text())["cases"]["2mm"]["outbound"]["samples"][0]["gravity"]
    np.testing.assert_allclose(case["tip_displacement_m"],control["forearm_tip_deflection_m"],rtol=1e-12,atol=0)
    np.testing.assert_allclose(case["peak_stress_pa"],control["peak_root_normal_stress_pa"],rtol=1e-12,atol=0)
