import json
import math
from projects.manipulator import embodiment_arch_interior_point_approach as model


def test_frozen_replay_reproduces_and_endpoint_geometry_is_retained():
    d = model.study()
    root = model.lineage.ik.route.local.base.fixed.bc.ROOT
    assert (root/"embodiment-arch-interior-point-approach-v1.json").read_bytes() == (
        json.dumps(d,indent=2,allow_nan=False)+"\n").encode()
    assert d["duration_s"] == 2*max(c["timing"]["minimum_common_segment_s"] for c in d["cases"])
    for c in d["cases"]:
        run = c["feedback"]
        assert run["passes_all"] and run["failure"] is None and run["clipped_commands"] == 0
        assert [cmd["time_s"] for cmd in run["commands"]] == [0, .025]
        assert len(c["samples"]) == 26
        assert math.isclose(c["samples"][-1]["error_m"],run["sites"][-1]["error_m"],abs_tol=1e-12)
        for pairs in c["endpoint_contacts"].values():
            assert len(pairs) == 15
            intersections = [p for p in pairs if p["common_volume_mm3"] > 0]
            assert len(intersections) == 4
            assert [p["pair"] for p in intersections if not p["adjacent"]] == [["base_column","forearm"]]
