import json
from pathlib import Path

import numpy as np
from projects.manipulator import embodiment_behavior_clone_detour_structure as model


def test_reproduce_entire_sampled_detour():
    path = Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-behavior-clone-detour-structure-v1.json"
    record = json.loads(path.read_text())
    assert record == model.study()
    for name, count in (("2mm",166),("3mm",202)):
        row = record["cases"][name]
        assert row["samples"] == count == row["elapsed_detour_s"]*48+1
        for metric, witness in row["peak_witnesses"].items():
            assert witness["payload_kg"] == .25 and 0 <= witness["elapsed_tick"] < count
            assert np.isclose(witness["tcp_displacement_norm_m"], np.linalg.norm(witness["tcp_displacement_world_m"]))
            assert witness["wrench_check_error_nm"] < 1e-9
            assert witness[metric] > 0
    thin, thick = (record["cases"][k] for k in ("2mm","3mm"))
    assert thin["forearm_mass_kg"] < thick["forearm_mass_kg"]
    for metric in model.METRICS:
        assert thin["peak_witnesses"][metric][metric] > thick["peak_witnesses"][metric][metric]
