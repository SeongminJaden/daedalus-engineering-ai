from hashlib import sha256
import json
from pathlib import Path

import numpy as np
import pytest

from scripts import workcell_bore_stability as model


def test_blind_to_target_and_common_shift():
    obs = {n:[i,2*i] for i,n in enumerate(sorted(model.NAMES))}
    target = "bushing-1-2"
    shifts = model.perturbations(obs,target)
    assert shifts.shape==(4,2) and shifts.any()
    obs[target] = [9999,9999]
    moved = {k:np.array(v)+[20,-35] for k,v in obs.items()}
    np.testing.assert_array_equal(shifts,model.perturbations(moved,target))
    del obs[target]
    with pytest.raises(ValueError):
        model.perturbations(obs,target)


def test_archived_warnings():
    root = Path(__file__).resolve().parents[1]/"docs/physical_ai"
    data = json.loads((root/"workcell-bore-stability-v1.json").read_bytes())
    parent = (root/"workcell-bore-occlusion-v1.json").read_bytes()
    assert data["parent_sha256"]==model.PARENT==sha256(parent).hexdigest()
    scores = []
    for label,rows in data["cases"].items():
        ref = json.loads(parent)["cases"][label]["sites"]
        obs = {k:v["observed_um"] for k,v in ref.items()}
        assert set(rows)==model.NAMES
        for name,r in rows.items():
            shifts = model.perturbations(obs,name)
            np.testing.assert_array_equal(shifts,r["deltas_um"])
            assert r["spread_warning"]==bool(np.max(np.linalg.norm(shifts,axis=1))>=10)
            assert r["observed_failure"]==(ref[name]["late"]["phase_fraction"]>0)
            assert not r["geometry_warning"] and r["adverse_fractions"]==[0.]*4
            scores.append((r["spread_warning"],r["observed_failure"]))
    assert scores.count((True,True))==5
    assert scores.count((True,False))==78
    assert scores.count((False,True))==1
