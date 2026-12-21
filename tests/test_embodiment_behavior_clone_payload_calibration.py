import json
from itertools import product

import numpy as np
import pytest

from projects.manipulator import embodiment_behavior_clone_payload_calibration as m


def test_rank_degeneracy_and_box_error_gains():
    x=np.array([[1.,2.,1.],[1.2,1.9,1.],[1.4,2.3,1.]])
    truth=np.array([.3,.25,.05])
    y=x@truth
    assert m.solve([x[0],x[1],x[0]],[y[0],y[1],y[0]])["status"]=="unobservable"
    result=m.solve(x,y)
    assert m.solve(x,x@[-.2,.3,.05])["status"]=="inconsistent_negative_mass"
    errors=[abs(np.linalg.solve(x,y+.001*np.array(c))-truth) for c in product((-1,1),repeat=3)]
    np.testing.assert_allclose(np.max(errors,axis=0),[.001*result["worst_parameter_error_per_nm"][k] for k in m.PARAMETERS])
    with pytest.raises(ValueError,match="finite"):
        m.solve(x,[np.nan,1,2])


def test_frozen_triple_fit_and_disjoint_validation():
    doc=m.study()
    assert doc==json.loads((m.prior.fb.bc.ROOT/"embodiment-behavior-clone-payload-calibration-v1.json").read_text())
    selected={r["pose_sha256"] for r in doc["fit_poses"]}
    validation={r["pose_sha256"] for r in doc["validation"]}
    assert doc["candidate_triples"]==364 and len(selected)==3 and len(validation)==11 and selected.isdisjoint(validation)
    assert doc["fit"]["rank"]==3
    for k,t in doc["synthetic_truth"].items():
        assert doc["fit"]["estimate"][k]==pytest.approx(t,abs=1e-11)
    assert max(abs(e) for r in doc["validation"] for e in r["physical_errors_nm"])<1e-12
    assert max(abs(r["shoulder_sensor_error_nm"]) for r in doc["validation"])<1e-12
