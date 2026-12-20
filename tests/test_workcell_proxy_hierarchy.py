from hashlib import sha256
import json

import numpy as np
import pytest
import trimesh

from scripts.workcell_proxy_hierarchy import hierarchy, placements
from scripts.workcell_proxy_precision import ROOT, round_trip


def test_serialized_children_and_coordinate_arithmetic():
    record = json.loads((ROOT/"workcell-proxy-hierarchy-v1.json").read_bytes())
    scene = trimesh.load_scene(ROOT/"workcell-bushing-collision-v1.glb", process=False)
    blob = hierarchy(scene)
    assert sha256(blob).hexdigest() == record["hierarchy"]["glb_sha256"]
    (_, local), (_, composed) = placements(scene, blob)
    assert len(local) == len(composed) == 36
    centered = round_trip(scene, 0)
    for name, delta in local.items():
        np.testing.assert_array_equal(delta, centered[name])
    assert record["local_children"]["failing_pairs"] == 0
    assert record["composed_world_float32"]["failing_pairs"] == record["flat_world"]["failing_pairs"] == 22
    assert max(np.linalg.norm(d) for d in composed.values()) > .0002
    with pytest.raises(ValueError, match="hierarchy"):
        placements(scene, blob.replace(b"cell-origin", b"bad--origin"))
