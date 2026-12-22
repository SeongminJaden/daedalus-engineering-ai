import json
from copy import deepcopy

import numpy as np
import pytest

from projects.manipulator import embodiment_arch_policy_residual as study


def test_reproduce_locked_fit_and_evaluation():
    source=study.previous.adapter.ROOT/"embodiment-arch-policy-residual-v1.json"
    record=json.loads(source.read_text())
    assert study.study()==record
    samples=record["training"]["observations"]
    assert len(samples)==6 and {o["split"] for o in samples}=={"development"}
    assert record["task_id"] not in {o["task_id"] for o in samples}
    assert len({o["record_id"] for o in samples})==2
    np.testing.assert_allclose(record["training"]["bias_m"],np.mean([o["goal_minus_actual_m"] for o in samples],axis=0))
    assert {tuple(c["path"]["rows"][0]["retained_q_rad"]) for c in record["cases"]}=={tuple(record["cases"][0]["path"]["rows"][0]["retained_q_rad"])}
    assert all(len(c["run"]["sites"])==4 for c in record["cases"])


def test_reject_held_out_routing_before_fit():
    dev=study.base.retime.policy.segments.load(*study.DEV)
    records=[r for r in dev["development"] if (r["family"],r["shape"],r["kp"],r["kd"],r["policy"])==
             ("diagonal_sweep","50x70x2",36,12,"clone")]
    contaminated=deepcopy(records)
    contaminated[0]["split"]="held_out"
    with pytest.raises(ValueError,match="development evidence"):
        study.fit(contaminated,dev["development_references"],study.arms()[1])
