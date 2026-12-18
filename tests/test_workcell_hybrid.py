import json

import numpy as np
import pytest

from scripts.workcell_hybrid import ROOT, predict, study


def test_common_shift_and_unobservable_target():
    nominal = np.indices((6, 6)).reshape(2, -1).T * .1
    tray = (nominal[:, 0] < .25) & (nominal[:, 1] < .25)
    observed = nominal + [.01, -.02]
    observed[0] = np.nan
    for v in predict(nominal, observed, tray, 0).values():
        np.testing.assert_allclose(v, [.01, -.02], atol=1e-14)


def test_drift_breaks_shared_translation_even_on_original():
    raw = (ROOT/"complex-workcell-001.glb").read_bytes()
    report = study(raw, candidate=True)
    assert not report["matches_web_400"]
    for r in report["cases"]:
        assert r["source"] == r["visual"]
        assert r["source"]["neighbours"]["clear"] == 36
        for method in ("global_shift", "external_shift"):
            assert r["source"][method]["clear"] == (0 if r["drift_x_um"] else 36)


def test_neighbour_replay_matches_all_previous_blocked_sites():
    report = json.loads((ROOT/"workcell-hybrid-v1.json").read_bytes())
    previous = json.loads((ROOT/"workcell-tray-motion-v1.json").read_bytes())
    for k in ("site_order", "visual_sha256", "collision_sha256", "source_sha256"):
        assert report[k] == previous[k]
    for case in report["cases"]:
        prior = next(c for c in previous["cases"] if c["angle_mrad"] == case["angle_mrad"])
        for key in ("source", "visual"):
            control = prior[key]["tray_rigid"]
            row = case[key]["neighbours"]
            assert row["minimum_um"] == pytest.approx(control["minimum_um"])
            assert row["blocked_indices"] == [i for i, v in enumerate(control["gaps_um"]) if v <= 0]
