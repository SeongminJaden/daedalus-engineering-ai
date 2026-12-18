import json

import numpy as np
import pytest

from scripts.workcell_radial_checks import ARCHIVE, ROOT, replay


def test_paired_checks_preserve_archived_inner_residuals():
    raw = ARCHIVE.read_bytes()
    run = replay(raw)
    assert json.loads(json.dumps(run)) == json.loads((ROOT/"workcell-radial-checks-v1.json").read_bytes())
    assert run["noise_pairs_um"] == [[-5,-5],[-5,5],[0,0],[5,5],[5,-5]]
    for check in run["cases"]:
        row = json.loads(raw)["cases"][check["fit_index"]]
        values = np.array(check["residuals_um"])
        np.testing.assert_allclose(values[:,0], np.take(row["validation_residuals_um"],[0,0,1,2,2]), atol=1e-8)
        assert values[0,1] == values[4,1] < values[2,1] < values[1,1] == values[3,1]


def test_small_residuals_do_not_guarantee_export_clearance():
    raw = ARCHIVE.read_bytes()
    rows = json.loads(raw)["cases"]
    passing = [(rows[c["fit_index"]]["source"]["clear"], rows[c["fit_index"]]["visual"]["clear"])
               for c in replay(raw)["cases"] if (np.abs(c["residuals_um"]) <= 5).all(axis=1).any()]
    assert len(passing) == 7
    assert {x for x,y in passing} == {40}
    assert {y for x,y in passing} == {2,3,4}


def test_refuse_other_truth():
    data = json.loads(ARCHIVE.read_bytes())
    data["truth_um"][-1] = 0
    with pytest.raises(ValueError):
        replay(json.dumps(data))
