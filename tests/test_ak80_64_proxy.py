import hashlib
import json
import math

import build123d as b
import pytest

from projects.manipulator import ak80_64_proxy as proxy


def test_exported_and_archived_step_have_one_full_envelope_and_drawing_side_circles(tmp_path):
    fresh = proxy.export(tmp_path)
    archived = json.loads((proxy.OUTPUT / "manifest.json").read_bytes())
    for directory, record in ((tmp_path,fresh), (proxy.OUTPUT,archived)):
        path = directory / record["step"]
        assert hashlib.sha256(path.read_bytes()).hexdigest() == record["step_sha256"]
        model = b.import_step(str(path))
        solid, = model.solids()
        assert solid.volume == pytest.approx(math.pi*49**2*61.9, rel=1e-10)
        rings = list(proxy.ring_signatures(model).elements())
        assert len(rings) == 52
        # For each marker, inspect both the entrance and bottom plane in millimetres.
        for count, pcd, radius, planes in [(8,85,1.5,[11.2,18.2]), (8,89,1.5,[53.9,43.9]),
                                           (6,28,2,[61.9,53.9]), (2,28,1.5,[61.9,58.9]),
                                           (1,0,10.5,[61.9,57.4])]:
            for plane in planes:
                assert sum(abs(2*math.hypot(x,y)-pcd)<2e-6 and r==radius and z==plane
                           for x,y,z,r in rings) == count
    assert fresh["features"] == archived["features"]
