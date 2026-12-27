import json
import pytest
import trimesh

from scripts import audit_app_grating_tube as study


def export(mesh):
    scene = trimesh.Scene()
    scene.add_geometry(mesh, node_name="grating-forearm", geom_name="grating-forearm")
    return scene.export(file_type="glb", include_normals=False)


def test_source_and_distinct_wall_failure():
    d = study.audit()
    assert d["input"]["triangles"] == 32768
    assert d["input"]["connected_components"] == 1 and d["input"]["local_pass"]
    assert not d["submission_authorized"] and not d["host_approved"]
    length, width, height, wall = study.dimensions()
    wrong = study.measure(export(study.tube(length, width, height, wall/2)))
    assert wrong["watertight"] and not wrong["local_pass"]
    assert wrong["slices"][0]["min_wall_mm"] == pytest.approx(wall*500, abs=.001)


def test_frame_and_open_surface_are_not_accepted():
    mesh = study.tube(*study.dimensions())
    moved = mesh.copy()
    moved.apply_translation([0, .001, 0])
    assert not study.measure(export(moved))["local_pass"]
    open_mesh = trimesh.Trimesh(vertices=mesh.vertices, faces=mesh.faces[:-1], process=True)
    result = study.measure(export(open_mesh))
    assert not result["watertight"] and not result["local_pass"]
    with pytest.raises(ValueError):
        study.tube(.1, .04, .09, .02)


def test_app_review_requires_bound_cloud_and_output(monkeypatch):
    blob = study.build()
    cloud = json.dumps(dict(session_id="session", run_id="cloud-run")).encode()
    receipt = dict(schema="daedalus.beta_run_receipt.v1", track="app", status="completed",
                   input_sha256=study.digest(blob), output_sha256=study.digest(blob),
                   cloud_receipt_sha256=study.digest(cloud), cloud_session_id="session", cloud_run_id="cloud-run",
                   run_id="optimizer", build="synthetic", preset="synthetic", receipt_reference="local",
                   settings_sha256=study.digest(b"settings"), quoted_credits=0, posted_debit=0, elapsed_seconds=0)
    monkeypatch.setattr(study, "planned_review", lambda *args: dict(status="declared_closed", blockers=[]))
    result = study.review({}, receipt, cloud, blob, "synthetic")
    assert result["status"] == "declared_bound" and result["measurement"]["local_pass"]
    assert not result["evidence_authenticity_verified"] and not result["spending_authorized"]
    assert study.draft_issue(result) is None
    length, width, height, wall = study.dimensions()
    thin = export(study.tube(length, width, height, wall/2))
    thin_receipt = dict(receipt, output_sha256=study.digest(thin))
    draft = study.draft_issue(study.review({}, thin_receipt, cloud, thin, "synthetic"))
    assert draft["mechanism"] == "wall_thickness_loss"
    assert draft["measured_wall_mm"] == pytest.approx(wall*500, abs=.001)
    assert draft["cloud_run_id"] == "cloud-run" and not draft["submitted"]
    assert study.draft_issue(dict(result, status="review_required")) is None
    open_mesh = study.tube(length, width, height, wall)
    open_blob = export(trimesh.Trimesh(vertices=open_mesh.vertices, faces=open_mesh.faces[:-1], process=True))
    open_receipt = dict(receipt, output_sha256=study.digest(open_blob))
    assert study.draft_issue(study.review({}, open_receipt, cloud, open_blob, "synthetic")) is None
    assert study.review({}, receipt, cloud+b" ", blob, "synthetic")["measurement"] is None
    monkeypatch.setattr(study, "planned_review", lambda *args: dict(status="review_required", blockers=["billing"]))
    assert study.review({}, receipt, cloud, blob, "synthetic")["blockers"] == ["billing"]
