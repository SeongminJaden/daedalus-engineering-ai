from itertools import product
import json

import numpy as np
import pytest
from scipy.spatial.transform import Rotation

from scripts.workcell_cable_tilt import HALF_MM, ROOT, archive, PARENT, padding, scene, witness


def test_envelopes_contain_extreme_rotations():
    corners = np.array(list(product((-1, 1), repeat=3)))
    error = np.array([.5, .05, 1.])
    for angle in (1.25, 2.5):
        margin = padding(angle, error)
        for axis in np.vstack((np.eye(3), corners/np.sqrt(3))):
            rot = Rotation.from_rotvec(np.radians(angle)*axis)
            for offset in corners*error:
                assert np.all(abs(rot.apply(corners*HALF_MM)+offset) <= HALF_MM+margin)
                inner = corners*(HALF_MM-margin)-offset
                assert np.all(abs(rot.inv().apply(inner)) <= HALF_MM)
    with pytest.raises(ValueError):
        padding(-1, error)


def test_rotated_source_contact_and_inner_interval():
    d = json.loads((ROOT/"workcell-web-400-cable-tilt.json").read_bytes())
    prior = archive("workcell-web-400-cable-registration.json", PARENT)
    sweep = archive("workcell-web-400-cable-sweep.json", prior["parent_sha256"])
    w = witness(scene(ROOT/"complex-workcell-001.glb", sweep["sha256"]["source"]))
    assert w == d["source_witness"]
    assert max(abs(np.array(w["local_mm"]))-HALF_MM) < -.01
    np.testing.assert_allclose(np.subtract(w["center_mm"], w["translation_mm"])[1:], [775.1, 85])
    assert np.all(abs(np.array(w["translation_mm"])) <= np.array(prior["xyz_error_um"])/1000)
    source, export = [r for r in d["rows"] if r["angle_deg"] == 1.25]
    assert not source["outer_s"]
    (a,b), = export["inner_s"]["2"]
    assert (b-a)*1000 == pytest.approx(24.357806)
