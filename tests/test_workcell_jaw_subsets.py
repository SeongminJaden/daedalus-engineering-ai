import json

import numpy as np
import pytest

from scripts.workcell_jaw_center import ROOT
from scripts.workcell_jaw_subsets import AXES, ANGLES, study


def test_subsets_and_omitted_direction_residuals():
    data = study()
    assert json.loads(json.dumps(data)) == json.loads((ROOT/"workcell-web-400-jaw-subsets.json").read_bytes())
    assert len(data["rows"]) == 6
    common = None
    for row in data["rows"]:
        assert len({tuple(t["angles_deg"]) for t in row["trials"]}) == 15
        passing = set()
        for t in row["trials"]:
            j, p = np.array(t["jaw_um"]), np.array(t["pin_um"])
            residual = row["target_um"]-AXES@j
            assert residual == pytest.approx(t["residuals_um"])
            assert t["peak_um"] == pytest.approx(max(abs(residual[ANGLES.index(a)]) for a in t["angles_deg"])+5)
            assert np.linalg.norm(j-p)+10 <= 80
            if t["reachable_pass"]:
                assert t["jaw_only_pass"] and t["peak_um"] <= 100
                passing.add(tuple(t["angles_deg"]))
        if row["jaws"] == "source":
            assert len(passing) == 15
        else:
            assert ANGLES not in passing
            common = passing if common is None else common & passing
    assert common == {(0,), (90,), (0, 90)}
