from hashlib import sha256
import json

import numpy as np
import pytest

from scripts import workcell_pin_vertical as model


def test_recompute_from_archived_deck_rays():
    root = model.prior.ROOT
    data = json.loads((root/"workcell-pin-vertical-v1.json").read_bytes())
    assert sha256((root/"workcell-pin-refinement-v1.json").read_bytes()).hexdigest()==model.PARENT==data["parent_sha256"]
    truth = np.array([json.loads(r)["retained_at_three_sections"] for r in
                      (root/"workcell-web-400-pin-retention.jsonl").read_text().splitlines()])
    threshold = json.loads((root/"workcell-pin-stride-v1.json").read_bytes())["threshold_mm"]
    with np.load(root/"workcell-web-400-pin-rasters.npz",allow_pickle=False) as raster:
        images = np.stack([raster[k] for k in ("source_y_m","removed_y_m","export_y_m")])
    ref = np.array([data["source_mm"],data["source_mm"],data["export_mm"]])
    rows = model.score(images,truth,threshold,ref)
    assert rows==data["cases"]
    for r in rows:
        assert (r["raw"]["failed_layouts"]==0)==(abs(r["bias_mm"])<=5)
        assert r["registered"]==rows[15]["raw"]
    assert rows[9]["raw"]["failed_layouts"]==3
    assert rows[21]["raw"]["failed_layouts"]==96


def test_reject_unverified_scene(tmp_path):
    bad = tmp_path/"wrong.glb"
    bad.write_bytes(b"wrong")
    with pytest.raises(ValueError,match="Incorrect scene"):
        model.reference(bad,"0"*64)
