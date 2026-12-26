import pytest

from scripts import review_gate_task_evidence as evidence


def clean_static():
    return dict(missing_nodes=[], added_nodes=[], changed_surface_nodes=[], changed_bushing_topology={})


def test_classification_keeps_uncertainty_and_failure_distinct():
    task = dict(status="screen_passed")
    mesh = dict(status="measured", unexpected_hit_pairs=0, unknown_pairs=0)
    assert evidence.classify(task, mesh, clean_static())["status"] == "screen_passed"
    static = dict(clean_static(), changed_surface_nodes=["remeshed"])
    result = evidence.classify(task, mesh, static)
    assert result["status"] == "review_required"
    assert result["review_items"] == ["stationary_changed_surface_nodes"]
    result = evidence.classify(task, dict(mesh, unknown_pairs=1), clean_static())
    assert result["status"] == "review_required"
    result = evidence.classify(task, dict(mesh, unexpected_hit_pairs=1), static)
    assert result["status"] == "screen_failed"
    assert result["blockers"] == ["unexpected_sampled_mesh_contact"]
    assert result["review_items"]
    assert evidence.classify(dict(status="unresolved"), dict(status="unresolved"),
                             clean_static())["status"] == "review_required"


@pytest.fixture(scope="module")
def controls():
    return evidence.measure(evidence.gate.source_blob()), evidence.measure(evidence.mesh.bounds.obstruction_control())


def test_full_scene_controls(controls):
    source, obstruction = controls
    assert source["status"] == "screen_passed"
    assert obstruction["status"] == "screen_failed"
    assert "unexpected_sampled_mesh_contact" in obstruction["blockers"]
    assert obstruction["static_comparison"]["added_nodes"] == ["synthetic-obstruction"]
    assert obstruction["mesh"]["unexpected_hit_pairs"] == 1


def test_mismatched_receipt_rejected():
    source = evidence.gate.source_blob()
    with pytest.raises(ValueError, match="mismatched"):
        evidence.review_web(dict(schema="daedalus.workcell_gate_receipt.v1", track="WEB", status="completed",
            source_sha256=evidence.gate.sha(source), output_sha256="0" * 64,
            settings_sha256="1" * 64, run_id="synthetic", build="synthetic"), source)
