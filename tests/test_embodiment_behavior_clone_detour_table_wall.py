import json
from pathlib import Path

import pytest
from projects.manipulator import embodiment_behavior_clone_detour_table_wall as model


def test_reproduction_and_true_property_mismatch_rejected():
    p=Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-behavior-clone-detour-table-wall-v1.json"
    doc=model.study()
    assert doc==json.loads(p.read_text())
    lut=model.adoption.lut
    fb=lut.timing.delayed.immediate.estimator.history.prior.matrix.reset.matched.timing.timing.prior.outbound.plant.prior.fb
    table=fb.dynamics.load(*model.adoption.SOURCE)["deterministic_evidence"]["table"]
    for case,row in doc["cases"].items():
        assert lut.lookup(table,doc["nominal_setup"],row["observed_q1_rad"])==row["lookup"]
        true_setup=dict(doc["nominal_setup"],rigid_properties_sha256=row["physical_properties_sha256"])
        if case!="nominal":
            with pytest.raises(ValueError,match="Incompatible"):
                lut.lookup(table,true_setup,row["observed_q1_rad"])
        else:
            assert lut.lookup(table,true_setup,row["observed_q1_rad"])==row["lookup"]
        assert row["apparent_payload_error_g"]==pytest.approx(1000*(row["lookup"]["estimate_kg"]-.275))
    assert doc["cases"]["thin"]["estimate_shift_from_nominal_g"]>0>doc["cases"]["thick"]["estimate_shift_from_nominal_g"]
