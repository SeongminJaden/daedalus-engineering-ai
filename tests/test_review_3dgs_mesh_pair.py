import json
import pytest

from scripts import review_3dgs_mesh_pair as study
from tests.test_app_bound_workcell_pair import fixture


def setup(track="web"):
    meshes = {m: study.geometry.control_mesh(m == "present") for m in ("present", "absent")}
    camera = b"synthetic local camera schema"
    rows = {m: dict(schema="daedalus.beta_run_receipt.v1", track=track, status="completed",
                    input_sha256=study.source.SOURCE_SHA, output_sha256=study.digest(blob),
                    camera_mode=m, camera_sha256=study.digest(camera) if m == "present" else None,
                    frame="fixture_world_m", units="m", run_id="run-" + m, build="synthetic",
                    preset="fixed", receipt_reference="local-" + m, settings_sha256=study.digest(b"settings"),
                    quoted_credits=0, posted_debit=0, elapsed_seconds=1) for m, blob in meshes.items()}
    return rows, meshes, camera


def test_web_matching_and_camera_or_settings_mismatch():
    rows, meshes, camera = setup()
    result = study.review(rows, meshes, camera)
    assert result["comparison"]["coverage_delta"]["guard"] == 98
    assert not result["spending_authorized"]
    with pytest.raises(ValueError, match="camera"):
        study.review(rows, meshes, camera + b"changed")
    rows["absent"]["settings_sha256"] = study.digest(b"changed")
    with pytest.raises(ValueError, match="settings"):
        study.review(rows, meshes, camera)


def test_app_requires_closed_distinct_cloud_receipts():
    rows, meshes, camera = setup("app")
    with pytest.raises(ValueError, match="cloud"):
        study.review(rows, meshes, camera)
    _, _, clouds, *_ = fixture()
    for mode, sid in zip(("present", "absent"), ("a", "b"), strict=True):
        record = json.loads(clouds[sid])
        rows[mode].update(cloud_session_id=sid, cloud_run_id=record["run_id"],
                          cloud_receipt_sha256=study.digest(clouds[sid]))
    result = study.review(rows, meshes, camera, clouds)
    assert result["track"] == "app" and not result["evidence_authenticity_verified"]
    clouds["b"] += b" "
    with pytest.raises(ValueError, match="hash"):
        study.review(rows, meshes, camera, clouds)
