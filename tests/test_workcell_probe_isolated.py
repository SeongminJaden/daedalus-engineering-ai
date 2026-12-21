import json

import numpy as np
import pytest

from scripts import workcell_probe_isolated as model


def archive():
    return json.loads((model.scan.ROOT/"workcell-web-400-probe-isolated.json").read_text())


def test_reject_translated_source_and_replay():
    source = model.scan.archive("cable-web-619.json",model.ISOLATED)["source"]
    tri = model.scan.scene(model.scan.ROOT/"cable-sweep-001.glb",source["sha256"])*1000
    model.check_frame(tri,source)
    with pytest.raises(ValueError):
        model.check_frame(tri+[0,.01,0],source)
    for row in archive()["cases"][:2]:
        assert row["mesh"]=="source"
        result = model.refine(model.route(row["omitted_tick"]),tri,np.array(archive()["xyz_error_mm"]),cap=.35)
        assert result["lower_mm"] == pytest.approx(row["lower_mm"],abs=1e-7)


def test_paired_paths():
    data = archive()
    assert data["parent_sha256"] == model.REFINED
    assert data["isolated_sha256"] == model.ISOLATED
    for key in ("source","job_617","job_619"):
        intact,missed = [r for r in data["cases"] if r["mesh"]==key]
        assert intact["omitted_tick"] is None and missed["omitted_tick"] == 48
        # Project one missed vertical increment onto the ramp normal.
        normal_loss = (2/48)/np.hypot(1,2/500)
        assert intact["lower_mm"]-missed["lower_mm"] == pytest.approx(normal_loss,abs=1e-7)
        for c in (intact,missed):
            assert c["status"]=="clear"
            assert .19 < c["lower_mm"] <= c["witness"]["upper_mm"] < c["lower_mm"]+1e-6
