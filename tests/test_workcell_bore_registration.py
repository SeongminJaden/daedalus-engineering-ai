from hashlib import sha256
import json
from pathlib import Path

import numpy as np
import pytest

from scripts import workcell_bore_registration as model


def test_holdout_and_common_translation():
    observed = {i:[25.,-18.] for i in range(36)}
    observed[0] = [np.nan,np.nan]
    observed[1] = [2000.,4000.]
    np.testing.assert_array_equal(model.estimate(observed,0),[25.,-18.])
    with pytest.raises(ValueError):
        model.estimate(observed,1)


def test_replay_registration():
    root = Path(__file__).resolve().parents[1]/"docs/physical_ai"
    parent = (root/"workcell-bore-offset-v1.json").read_bytes()
    data = json.loads((root/"workcell-bore-registration-v1.json").read_bytes())
    assert data["parent_sha256"]==model.PARENT==sha256(parent).hexdigest()
    cases = data["cases"]
    obs = {k:r["observed_um"] for k,r in cases.items()}
    for k,r in cases.items():
        np.testing.assert_array_equal(model.estimate(obs,k),r["estimated_um"])
    ref = next(r for r in json.loads(parent)["cases"] if r["heading_deg"]==0 and r["offset_um"]==25)
    assert cases[model.offset.SITE]["raw"]["late"]==ref["late"]
    for key,count in (("raw",4),("corrected",1)):
        assert sum(r[key]["late"]["phase_fraction"]>0 for r in cases.values())==count
        assert all(r[key]["early"]["phase_fraction"]==0 for r in cases.values())
