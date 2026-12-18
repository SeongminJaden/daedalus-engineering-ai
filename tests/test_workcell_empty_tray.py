import json

import pytest
import trimesh

from scripts.workcell_empty_tray import ROOT, inspect, load, study


def test_shared_mesh_and_original_produce_same_unloaded_floor():
    report = study(ROOT/"workcell-reuse-001.glb")
    assert not report["matches_web_400"]
    assert report["source"]["rings"] == report["local"]["rings"]
    assert not report["candidate"]["failures"]
    assert sum(r["passed"] for r in report["candidate"]["rings"]) == 3456


def test_shim_at_one_archived_ray_changes_both_identity_and_height():
    record = json.loads((ROOT/"workcell-empty-tray-400.json").read_bytes())
    witness = max(record["candidate"]["failures"], key=lambda r: r["offset_mm"])
    scene = load((ROOT/"complex-workcell-001.glb").read_bytes())
    shim = trimesh.creation.box(extents=[.0006, .001, .0006])
    x, z = witness["xz_m"]
    shim.apply_translation([x, .7465, z])
    scene.add_geometry(shim, node_name="shim", geom_name="shim")
    observed = inspect(scene.export(file_type="glb"))
    failure, = observed["failures"]
    assert failure["observed"] == "shim" and failure["offset_mm"] == pytest.approx(1., abs=.0001)
    assert failure["xz_m"] == witness["xz_m"]
    scene.delete_geometry("bushing-3-7")
    with pytest.raises(ValueError, match="placements"):
        inspect(scene.export(file_type="glb"))
