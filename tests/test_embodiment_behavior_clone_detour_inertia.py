import json
from pathlib import Path

import numpy as np
from projects.manipulator import embodiment_behavior_clone_detour_inertia as model


def test_reproduction_and_vector_balance():
    path=Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-behavior-clone-detour-inertia-v1.json"
    record=json.loads(path.read_text())
    assert model.study()==record
    for legs in record["cases"].values():
        for leg in legs.values():
            for row in leg["samples"]:
                for kind,unit in (("force","n"),("moment","nm")):
                    np.testing.assert_allclose(row[f"effective_{kind}_{unit}"],np.add(
                        row[f"gravity_{kind}_{unit}"],row[f"inertial_{kind}_{unit}"]),rtol=0,atol=1e-12)
                assert row["elbow_torque_error_nm"]<1e-8


def test_rest_limit_and_incremental_payload_force():
    original=model.replay.structural.beam.split.model.source.matched.inputs()[-2]
    plant=model.replay.structural.beam.section_arm(original,(50,70,2))
    data=model.fb.dynamics.load(*model.SOURCE)
    q=np.array(data["cases"]["2mm"]["legs"]["outbound"]["samples"][0]["q_rad"])
    z=np.zeros_like(q)
    still=model.evaluate(plant,q,z,z,.25)
    empty=model.evaluate(plant,q,z,z,0.)
    assert still["inertial_bending_nm"]==still["bending_change_nm"]==0.
    assert np.isclose(np.linalg.norm(np.subtract(still["effective_force_n"],empty["effective_force_n"])),
                      .25*np.linalg.norm(model.distributed.gravity_vector()))
