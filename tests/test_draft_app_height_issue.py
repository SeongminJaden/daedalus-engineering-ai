from copy import deepcopy
import io

import pytest
import trimesh

from scripts.audit_app_spatial_texture import compare
from scripts.audit_app_stress_texture import reference
from scripts.draft_app_height_issue import draft


def test_height_draft_requires_bound_complete_measurement():
    source = reference("surface-128-512.glb")
    scene = trimesh.load_scene(io.BytesIO(source), file_type="glb", process=False)
    for mesh in scene.geometry.values():
        mesh.vertices[:, 2] += .0003
    screen = compare("surface-128-512.glb", scene.export(file_type="glb"), 2)
    packet = dict(schema="daedalus.app_return_evidence.v1", case_id="stress-base",
                  supplied_sha256=screen["supplied_sha256"], texture_registration=screen,
                  measurement={k: screen[k] for k in ("source_sha256", "supplied_sha256")})
    result = draft(packet)
    assert result["affected_probes"] == 289
    assert not result["service_issue_verified"] and not result["submission_authorized"]
    broken = deepcopy(packet)
    broken["texture_registration"]["rows"].pop()
    with pytest.raises(ValueError, match="complete"):
        draft(broken)
    broken = deepcopy(packet)
    broken["measurement"]["supplied_sha256"] = "a"*64
    with pytest.raises(ValueError, match="binding"):
        draft(broken)
