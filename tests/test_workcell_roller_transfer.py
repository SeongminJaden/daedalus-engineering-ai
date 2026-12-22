from hashlib import sha256
import json

import numpy as np

from scripts import workcell_roller_transfer as study


def test_fit_replays_omitted_depth_at_fixed_pose():
    a = np.arange(24)*np.pi/12
    hull = 20*np.column_stack((np.cos(a), np.sin(a)))
    x = np.repeat([-8., -4., -1., 0., 1., 4., 8.], 3)
    y = np.interp(x, *study.phase.prior.rotated(hull, 0).T)
    y[x == 0] += .4
    result = study.fit(hull, x, y, [-8, -4, 1, 4, 8])
    assert result["decision"] == "pass"
    assert result["full_witness_peak_mm"] > .39


def test_frozen_columns_do_not_preserve_all_rejections():
    raw = (study.ROOT / "workcell-roller-minimum-v1.json").read_bytes()
    doc = json.loads((study.ROOT / "workcell-roller-transfer-v1.json").read_text())
    assert sha256(raw).hexdigest() == study.PARENT == doc["parent_sha256"]
    rows = doc["cases"]
    assert [r["roller"] for r in rows] == sorted(set(range(24)) - {12,13,17,23})
    for r in rows:
        assert r["owners"] == [f"roller-{r['roller']:02d}"]
        assert [s["columns_mm"] for s in r["reduced"]] == json.loads(raw)["minimum_sets_mm"]
        for fit in [r["full"], *r["reduced"]]:
            if fit["decision"] == "pass":
                assert fit["upper_mm"] <= .1
            else:
                assert fit["lower_mm"] > .1
            assert fit["full_witness_peak_mm"] >= r["full"]["lower_mm"]
    failures = [r for r in rows if r["full"]["decision"] == "fail"]
    assert len(failures) == 14
    assert [sum(r["reduced"][i]["decision"] == "fail" for r in failures) for i in range(3)] == [8,8,4]
    assert [r["roller"] for r in failures if all(s["decision"] == "pass" for s in r["reduced"])] == [2,9,10]
