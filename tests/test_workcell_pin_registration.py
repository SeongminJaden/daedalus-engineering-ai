import json

import numpy as np

from scripts import workcell_pin_registration as model


def test_replay_and_registration_boundary():
    doc = json.loads((model.prior.ROOT/"workcell-pin-registration-v1.json").read_bytes())
    assert model.study()==doc
    for case,limit in zip(doc["cases"],(7,3),strict=True):
        stride = case["stride"]
        assert sum(r["layouts"] for r in case["rings"])==17**2*stride**2
        assert len(case["starts"])==(16+stride)**2
        assert all(r["joint_passes"]==r["layouts"] for r in case["rings"][:limit+1])
        edge = case["rings"][limit+1]
        assert edge["joint_passes"]<edge["layouts"]
        assert edge["worst"]["margin_mm"]<0


def test_direct_crop_at_first_sparse_failure():
    root = model.prior.ROOT
    threshold = json.loads((root/"workcell-pin-stride-v1.json").read_bytes())["threshold_mm"]
    truth = np.array([json.loads(row)["retained_at_three_sections"] for row in
                      (root/"workcell-web-400-pin-retention.jsonl").read_text().splitlines()])
    with np.load(root/"workcell-web-400-pin-rasters.npz",allow_pickle=False) as data:
        names = data["site"]
        images = np.stack([data[k] for k in ("source_y_m","removed_y_m","export_y_m")])
    failures = []
    for dx in range(-4,5):
        for dz in range(-4,5):
            if max(abs(dx),abs(dz))!=4:
                continue
            crop = images[:,:,8-dz:24-dz,8+dx:40+dx]
            for row in model.prior.sweep(crop,truth,names,threshold,0,4)["phases"]:
                assert not (row["source_misses"] or row["removal_false_alarms"] or row["false_positive"])
                if row["false_negative"]:
                    failures.append((dz,row["false_negative"]))
    assert failures==[(4,["pin-17-1"])]*8
