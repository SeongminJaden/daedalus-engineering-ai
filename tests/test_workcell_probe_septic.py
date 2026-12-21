import json
from pathlib import Path

import numpy as np
import pytest

from scripts.workcell_probe_septic import PARENT, SEPTIC, metrics, ramps


def test_septic_joins_and_extrema():
    for order in (1,2,3):
        assert SEPTIC.deriv(order)(0)==SEPTIC.deriv(order)(1)==0
    assert SEPTIC.integ()(1)==pytest.approx(.5)
    m = metrics(SEPTIC,1.,1.)
    assert m["velocity_mm_s"]==pytest.approx(35/16)
    assert m["acceleration_mm_s2"]==pytest.approx(84*np.sqrt(5)/25)
    assert m["jerk_mm_s3"]==pytest.approx(52.5)
    assert m["rms_jerk_mm_s3"]==pytest.approx(np.sqrt(1120))


def test_archive_and_tradeoffs():
    data = json.loads((Path(__file__).parents[1]/"docs/physical_ai/workcell-web-400-probe-septic.json").read_text())
    prior = ramps.archive("workcell-web-400-probe-ramps.json",PARENT)
    assert data["parent_sha256"]==PARENT
    controls = {(r["ramp_mm"],p["axial_mm_s"]):r for r in prior["cases"] for p in r["peaks"]}
    for r in data["cases"]:
        ref = controls.pop((r["ramp_mm"],r["axial_mm_s"]))
        assert r["lower_mm"]=={k:min(v) for k,v in ref["lower_mm"].items()}
        q,s = r["quintic"],r["septic"]
        assert s==pytest.approx(metrics(SEPTIC,prior["lift_mm"],r["ramp_mm"]/r["axial_mm_s"]))
        assert s["jerk_mm_s3"]==pytest.approx(.875*q["jerk_mm_s3"])
        assert s["rms_jerk_mm_s3"]>q["rms_jerk_mm_s3"]
    assert not controls
