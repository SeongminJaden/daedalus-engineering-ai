import json

import numpy as np

from scripts.workcell_tray_motion import ROOT, study


def test_source_control_tracks_rotation_only_with_local_rigid_fit():
    report = study((ROOT/"complex-workcell-001.glb").read_bytes(), candidate=True)
    assert not report["matches_web_400"]
    for case in report["cases"]:
        assert case["source"] == case["visual"]
        assert case["source"]["tray_rigid"]["clear"] == 36
        expected = 36 if abs(case["angle_mrad"]) <= .1 else 4
        for key in ("global_shift", "global_rigid", "tray_shift"):
            assert case["source"][key]["clear"] == expected


def test_co_rotating_collision_facets_and_fit_preserve_individual_gaps():
    report = json.loads((ROOT/"workcell-tray-motion-v1.json").read_bytes())
    prior = json.loads((ROOT/"workcell-flange-centers-v1.json").read_bytes())
    assert report["visual_sha256"] == prior["visual_sha256"]
    zero = report["cases"][0]
    assert zero["angle_mrad"] == 0
    old = prior["methods"]["circle"]["other_35"]["gap_um"]
    np.testing.assert_allclose(zero["visual"]["global_rigid"]["gaps_um"],
                               [old[k] for k in report["site_order"]], atol=1e-8, rtol=0)
    for case in report["cases"]:
        for name in ("visual", "source"):
            np.testing.assert_allclose(case[name]["tray_rigid"]["gaps_um"],
                                       zero[name]["tray_rigid"]["gaps_um"], atol=1e-8, rtol=0)
            for row in case[name].values():
                assert len(row["gaps_um"]) == 36
                assert sum(v > 0 for v in row["gaps_um"]) == row["clear"]
        assert case["visual"]["tray_rigid"]["clear"] == 12
