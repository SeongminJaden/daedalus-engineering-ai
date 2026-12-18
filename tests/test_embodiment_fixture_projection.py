import json
import numpy as np
from projects.manipulator.embodiment_fixture_projection import ROOT, project


def test_rotated_normal_and_signed_cancellation():
    # Local Z points along base X; local X points along negative base Z.
    rotation = np.array([[0.,0.,1.],[0.,1.,0.],[-1.,0.,0.]])
    row = project(rotation,np.array([2.,1.,0.]),np.array([-2.,0.,3.]))
    assert row["displacement"]["normal_m"] == -2.
    assert row["displacement"]["tangential_m"] == 3.
    assert row["loaded"]["local_xyz_m"] == [-3.,1.,0.]
    assert row["loaded"]["norm_m"] == np.sqrt(10)


def test_archive_knot_sides_and_threshold_replay():
    archive = json.loads((ROOT/"embodiment-fixture-projection-v1.json").read_bytes())
    cells = archive["cases"]
    assert len(cells)==8
    assert sum(c["sites"] for c in cells)==864
    for c in cells:
        assert len(c["knots"])==13
        for k in c["knots"]:
            assert len(k["sides"])==(1 if k["index"] in (0,12) else 2)
            assert k["all_loaded_sides_pass"]==all(s["loaded_m"]<=archive["ik_position_limit_m"] for s in k["sides"])
        assert c["changed_knots"]==13
