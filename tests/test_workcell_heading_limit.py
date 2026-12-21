import json
import math

import numpy as np
import pytest

from scripts.workcell_heading_limit import interval, study, travel


def test_analytic_square_bore():
    normals = np.vstack([np.eye(2), -np.eye(2)])
    support = np.full(4, travel.RADIUS + (travel.ERROR_UM+1)*1e-6)
    offset = np.array([10e-6, 0.])
    assert interval(offset, normals, support, 0.) == pytest.approx((9,10))
    angle = math.radians(6)
    assert interval(offset, normals, support, angle) == pytest.approx((9/math.cos(angle),1/math.sin(angle)))
    assert interval(offset, normals, support, math.radians(7)) is None
    with pytest.raises(ValueError):
        interval(offset*0, normals, support, angle)


def test_discrete_and_continuous_thresholds():
    result = study()
    assert json.loads(json.dumps(result)) == json.loads((travel.ROOT/"workcell-heading-limit-400.json").read_bytes())
    assert len(result["sites"]) == 4
    for site in result["sites"].values():
        a,b = site["clear"], site["grid_failure"]
        assert b["bound_deg"] - a["bound_deg"] == pytest.approx(.001)
        assert a["contact_mm"] is None and b["contact_mm"] is not None
        assert b["interval_um"] is None and b["bound_deg"] == site["continuous_failure_deg"]
        lo,hi = a["interval_um"]
        assert lo < a["command_um"] <= hi
