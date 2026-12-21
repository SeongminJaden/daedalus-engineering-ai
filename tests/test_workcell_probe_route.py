from collections import Counter
import json

import numpy as np

from scripts.workcell_probe_route import ROOT, route, lower_gap, archive, PARENT, scene, support_bounds


def test_connected_serpentine_path():
    legs = list(route())
    assert Counter(p for _,p,_,_ in legs) == dict(approach=8, scan=8, retract=8, transfer=7)
    assert all(previous[3] == current[2] for previous, current in zip(legs, legs[1:]))
    assert sum(np.linalg.norm(np.subtract(a,b)) for _,_,a,b in legs) == 9663
    assert all(a[1] == b[1] == 833.6 for _,p,a,b in legs if p == "transfer")
    assert [a[0] for _,p,a,_ in legs if p == "scan"] == [25,1125]*4


def test_source_and_export_labels():
    d = json.loads((ROOT/"workcell-web-400-probe-route.json").read_bytes())
    mount = archive("workcell-web-400-probe-mount.json", PARENT)
    stem = archive("workcell-web-400-probe-stem.json", mount["parent_sha256"])
    ball = archive("workcell-web-400-spherical-tip.json", stem["parent_sha256"])
    tilt = archive("workcell-web-400-cable-tilt.json", ball["parent_sha256"])
    reg = archive("workcell-web-400-cable-registration.json", tilt["parent_sha256"])
    sweep = archive("workcell-web-400-cable-sweep.json", reg["parent_sha256"])
    tri = scene(ROOT/"complex-workcell-001.glb", sweep["sha256"]["source"])*1000
    error = np.array(ball["xyz_error_mm"])
    assert support_bounds(tri,error) == d["cases"]["source"]["support_lower"]
    for model, case in d["cases"].items():
        assert min(case["support_lower"].values()) > 10
        for leg, (lane, phase, a, b) in zip(case["legs"], route(), strict=True):
            assert (leg["lane"], leg["phase"], leg["start_mm"], leg["end_mm"]) == (lane,phase,a,b)
            if phase == "scan":
                assert leg["ball"] == ball["cases"][model]["100"][lane]
            else:
                assert leg["ball"]["lower_mm"] > 0
                if model == "source":
                    assert lower_gap(tri,np.minimum(a,b)-error,np.maximum(a,b)+error) > 0
        failures = [(r["lane"], r["phase"]) for r in case["legs"] if r["ball"]["status"] != "clear"]
        assert failures == ([(2,"scan")] if model == "export" else [])
