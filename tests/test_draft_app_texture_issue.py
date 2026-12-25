from copy import deepcopy
import io

import pytest
import trimesh
from PIL import Image

from scripts.audit_app_spatial_texture import compare
from scripts.audit_app_stress_texture import reference
from scripts.draft_app_texture_issue import draft


def test_local_draft_requires_real_bound_finding():
    source = reference("surface-128-512.glb")
    scene = trimesh.load_scene(io.BytesIO(source), file_type="glb", process=False)
    material = next(iter(scene.geometry.values())).visual.material
    material.baseColorTexture = material.baseColorTexture.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    screen = compare("surface-128-512.glb", scene.export(file_type="glb"), 2)
    packet = dict(schema="daedalus.app_return_evidence.v1", case_id="stress-base",
                  supplied_sha256=screen["supplied_sha256"], measurement={
                      k: screen[k] for k in ("source_sha256", "supplied_sha256")},
                  texture_registration=screen)
    report = draft(packet, "image")
    assert report["affected_probes"] == 289
    assert not report["service_issue_verified"] and not report["submission_authorized"]
    assert "unverified" in report["markdown"] and report["supplied_sha256"] in report["markdown"]
    with pytest.raises(ValueError, match="No sampled finding"):
        draft(packet, "mapping")
    altered = deepcopy(packet)
    altered["texture_registration"]["supplied_sha256"] = "a"*64
    with pytest.raises(ValueError, match="binding"):
        draft(altered, "image")
