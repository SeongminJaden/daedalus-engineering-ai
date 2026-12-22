import json
from pathlib import Path
import numpy as np
import pytest
from projects.manipulator import embodiment_behavior_clone_detour_pose_table as model


def test_grid_projection_boundary_and_setup_rejection():
    calls=[]
    def predictor(m):
        calls.append(m)
        return np.arange(1,7)*m
    setup={"q0_rad":[.1]*6,"applied_nm":[1.]*6}
    table=model.build(setup,predictor)
    assert tuple(calls)==model.GRID_KG
    assert model.lookup(table,setup,np.arange(1,7)*.2334)["estimate_kg"]==pytest.approx(.2334)
    assert model.lookup(table,setup,np.arange(1,7)*.5)["estimate_kg"]==pytest.approx(.4)
    for k in setup:
        with pytest.raises(ValueError):
            model.lookup(table,{**setup,k:[.2]*6},np.zeros(6))
    with pytest.raises(ValueError):
        model.lookup(model.build(setup,lambda _:np.zeros(6)),setup,np.zeros(6))


def test_verified_lookup_and_bounded_timing_summary():
    path=Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-behavior-clone-detour-pose-table-v1.json"
    doc=json.loads(path.read_text())
    proof,t=doc["deterministic_evidence"],doc["measured_timing"]
    table=proof["table"]
    fb=model.timing.delayed.immediate.estimator.history.prior.matrix.reset.matched.timing.timing.prior.outbound.plant.prior.fb
    full=fb.dynamics.load(*model.timing.delayed.immediate.SOURCE)
    (r,)=[r for r in full["rows"] if r["bin_rad"]==.0001]
    assert fb.bc._digest(table)==proof["table_sha256"]
    assert model.lookup(table,table["setup"],r["observations"]["q1_rad"])==proof["lookup"]
    assert proof["lookup_minus_full_fit_g"]==pytest.approx(1000*(proof["lookup"]["estimate_kg"]-r["fit"]["estimate_kg"]))
    assert len(proof["midpoint_checks"])==30
    assert 0<t["online_min_ns"]<=t["online_median_ns"]<=t["online_max_ns"]
    assert 0<=t["within_one_period"]<=t["online_lookup_count"]==1000
