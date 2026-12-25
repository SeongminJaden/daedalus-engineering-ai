from copy import deepcopy

import pytest

from scripts.audit_app_stress_texture import reference
from scripts.build_app_return_evidence import packet
from scripts.select_app_return_tradeoff import select


def test_real_source_packet_and_budget_rejection():
    source = reference("surface-128-512.glb")
    p = packet("stress-base", source, 2, texture_registration=True,
               surface_topology=True, resource_profile=True)
    payload = p["resource_profile"]["supplied"]["hypothetical_payload_bytes"]
    assert select([p], payload)["selected_sha256"] == p["supplied_sha256"]
    bad = select([p], payload-1)
    assert bad["selected_sha256"] is None
    assert bad["rows"][p["supplied_sha256"]]["failed_screens"] == ["payload"]
    with pytest.raises(ValueError, match="duplicate"):
        select([p, p], payload)
    changed = deepcopy(p)
    changed["boundary_registration"]["supplied_sha256"] = "a"*64
    with pytest.raises(ValueError, match="mismatched"):
        select([changed], payload)

def test_rejects_permissive_or_inconsistent_quality_limits():
    p = packet("stress-base", reference("surface-128-512.glb"), 2,
               texture_registration=True, surface_topology=True, resource_profile=True)
    for section, field, value in (("", "tolerance", 255),
                                  ("texture_registration", "tolerance_rgb_levels", 255),
                                  ("texture_registration", "height_tolerance_mm", 10),
                                  ("geometry_screen", "tolerance_mm", 10)):
        changed = deepcopy(p)
        target = changed if not section else (changed["measurement"][section]
                 if section == "geometry_screen" else changed[section])
        target[field] = value
        with pytest.raises(ValueError, match="quality limits"):
            select([changed], 120_000_000)


def test_rejects_inconsistent_probe_summary_and_nonfinite_rows():
    p = packet("stress-base", reference("surface-128-512.glb"), 2,
               texture_registration=True, surface_topology=True, resource_profile=True)
    for field, value in (("height_delta_mm", 1.), ("max_rgb_error", 4.),
                         ("uv_error", float("nan")), ("x", .9)):
        altered = deepcopy(p)
        altered["texture_registration"]["rows"][0][field] = value
        result = select([altered], 120_000_000)
        assert result["selected_sha256"] is None
        assert "texture" in result["rows"][p["supplied_sha256"]]["failed_screens"]


def test_consistent_nonzero_spatial_errors_are_valid_measurements():
    import io
    import trimesh
    from PIL import Image
    from scripts.audit_app_spatial_texture import compare
    from scripts.validate_app_spatial_rows import texture_rows_consistent

    source = reference("surface-128-512.glb")
    scene = trimesh.load_scene(io.BytesIO(source), file_type="glb", process=False)
    material = next(iter(scene.geometry.values())).visual.material
    material.baseColorTexture = material.baseColorTexture.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    result = compare("surface-128-512.glb", scene.export(file_type="glb"), 2)
    assert result["probes_above_rgb_tolerance"] > 0
    assert texture_rows_consistent(result)


def test_manual_completion_rejects_inconsistent_spatial_rows():
    from scripts.bind_app_control_completion import completion

    p = packet("stress-base", reference("surface-128-512.glb"), 2,
               texture_registration=True, surface_topology=True, resource_profile=True)
    a, b = p["measurement"]["source_sha256"], p["supplied_sha256"]
    record = dict(manual_receipt_verified=True, billing_final_verified=True, control_pass_verified=True,
                  verification_reference="synthetic", input_sha256=a, packet=p,
                  receipt=dict(schema="daedalus.beta_run_receipt.v1", track="app", run_id="synthetic",
                               input_sha256=a, output_sha256=b, status="completed", build="test",
                               preset="test", receipt_reference="test", elapsed_seconds=1,
                               quoted_credits=2, posted_debit=1))
    assert completion(record) == a
    p["texture_registration"]["rows"][0]["height_delta_mm"] = 1.
    with pytest.raises(ValueError, match="rows disagree"):
        completion(record)
