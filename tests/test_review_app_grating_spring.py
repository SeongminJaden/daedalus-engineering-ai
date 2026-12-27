import json

import trimesh

from scripts import review_app_grating_spring as review


def test_bound_lost_sections_and_cloud_guards(monkeypatch):
    spring = review.spring
    source = spring.build()
    turns, diameter, wire = spring.dimensions()
    scene = trimesh.Scene()
    scene.add_geometry(spring.mesh_for(turns-1, diameter, wire), node_name="grating-spring", geom_name="grating-spring")
    returned = scene.export(file_type="glb", include_normals=False)
    cloud = json.dumps(dict(session_id="session", run_id="cloud-run")).encode()
    receipt = dict(schema="daedalus.beta_run_receipt.v1", track="app", status="completed",
                   input_sha256=spring.digest(source), output_sha256=spring.digest(returned),
                   cloud_receipt_sha256=spring.digest(cloud), cloud_session_id="session", cloud_run_id="cloud-run",
                   run_id="optimizer", build="synthetic", preset="synthetic", receipt_reference="local",
                   settings_sha256=spring.digest(b"settings"), quoted_credits=0, posted_debit=0, elapsed_seconds=0)
    monkeypatch.setattr(review, "planned_review", lambda *args: dict(status="declared_closed", blockers=[]))
    checked = review.review({}, receipt, cloud, returned, "synthetic")
    draft = review.draft(checked)
    assert draft["expected_sections_per_side"] == 23 and draft["observed_sections_per_side"] == 22
    assert not draft["submitted"] and not checked["evidence_authenticity_verified"]
    assert review.draft_pitch(checked) is None
    shifted = trimesh.Scene()
    shifted.add_geometry(spring.mesh_for(turns, diameter, wire, pitch_factor=1.15),
                         node_name="grating-spring", geom_name="grating-spring")
    shifted_bytes = shifted.export(file_type="glb", include_normals=False)
    pitch_receipt = dict(receipt, output_sha256=spring.digest(shifted_bytes))
    pitch = review.draft_pitch(review.review({}, pitch_receipt, cloud, shifted_bytes, "synthetic"))
    assert pitch["mechanism"] == "pitch_change"
    assert pitch["observed_pitch_range_m"][0] > pitch["expected_pitch_m"]
    thinner = trimesh.Scene()
    thinner.add_geometry(spring.mesh_for(turns, diameter, wire, wire_scale=.97),
                         node_name="grating-spring", geom_name="grating-spring")
    thin_bytes = thinner.export(file_type="glb", include_normals=False)
    thin_receipt = dict(receipt, output_sha256=spring.digest(thin_bytes))
    thin = review.review({}, thin_receipt, cloud, thin_bytes, "synthetic")
    wire_draft = review.draft_wire(thin)
    assert wire_draft["mechanism"] == "axial_wire_diameter_change"
    assert wire_draft["observed_axial_diameter_range_m"][1] < wire
    assert review.draft_pitch(thin) is None and review.draft_wire(checked) is None
    elliptical = trimesh.Scene()
    elliptical.add_geometry(spring.mesh_for(turns, diameter, wire, radial_scale=.95),
                            node_name="grating-spring", geom_name="grating-spring")
    elliptical_bytes = elliptical.export(file_type="glb", include_normals=False)
    elliptical_receipt = dict(receipt, output_sha256=spring.digest(elliptical_bytes))
    elliptical_review = review.review({}, elliptical_receipt, cloud, elliptical_bytes, "synthetic")
    radial_draft = review.draft_radial(elliptical_review)
    assert radial_draft["mechanism"] == "radial_section_width_change"
    assert radial_draft["observed_radial_width_range_m"][1] < wire
    assert review.draft_radial(thin) is None and review.draft_radial(checked) is None
    assert review.draft_pitch(elliptical_review) is None
    assert review.review({}, receipt, cloud+b" ", returned, "synthetic")["measurement"] is None
    assert review.draft(dict(checked, measurement=dict(checked["measurement"], positive_sections=0, negative_sections=0))) is None
    monkeypatch.setattr(review, "planned_review", lambda *args: dict(status="review_required", blockers=["billing"]))
    assert review.review({}, receipt, cloud, returned, "synthetic")["blockers"] == ["billing"]
