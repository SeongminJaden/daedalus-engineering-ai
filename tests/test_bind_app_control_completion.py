import pytest

from scripts.bind_app_control_completion import completion


def fixture():
    a,b = "a"*64,"b"*64
    return dict(manual_receipt_verified=True,billing_final_verified=True,control_pass_verified=True,verification_reference="synthetic",
                input_sha256=a,packet=dict(schema="daedalus.app_return_evidence.v1",supplied_sha256=b,
                    measurement=dict(source_sha256=a,supplied_sha256=b)),
                receipt=dict(schema="daedalus.beta_run_receipt.v1",track="app",run_id="synthetic",
                             input_sha256=a,output_sha256=b,status="completed",build="test",
                             preset="test",receipt_reference="test",elapsed_seconds=1,
                             quoted_credits=2,posted_debit=1))


def test_manual_binding_required():
    assert completion(fixture()) == "a"*64
    record = fixture()
    record["billing_final_verified"] = False
    with pytest.raises(ValueError,match="verification"):
        completion(record)


def test_wrong_track_and_unfinished_receipt_block():
    record = fixture()
    record["receipt"]["track"] = "web"
    with pytest.raises(ValueError,match="track"):
        completion(record)
    record = fixture()
    record["receipt"]["status"] = "pending"
    with pytest.raises(ValueError,match="review"):
        completion(record)

def test_measurement_must_match_input_and_output():
    record = fixture()
    record["packet"]["measurement"]["source_sha256"] = "c"*64
    with pytest.raises(ValueError,match="measurement"):
        completion(record)


def test_real_smoke_packet_binds_to_exact_planned_source():
    from scripts.build_app_return_evidence import packet
    from scripts.compare_app_conveyor_sections import source_bytes, digest

    source = source_bytes("conveyor-4.glb")
    evidence = packet("smoke", source, 0.1)
    assert evidence["measurement"]["source_sha256"] == digest(source)
    assert evidence["measurement"]["supplied_sha256"] == digest(source)
    assert evidence["measurement"]["passes_section_screen"]


def test_bound_smoke_unlocks_planning_only():
    from scripts.build_app_return_evidence import packet
    from scripts.compare_app_conveyor_sections import source_bytes, digest
    from scripts.plan_app_input_controls import plan

    source = source_bytes("conveyor-4.glb")
    p = packet("smoke",source,0.1)
    a,b = digest(source),p["supplied_sha256"]
    record = dict(manual_receipt_verified=True,billing_final_verified=True,control_pass_verified=True,verification_reference="synthetic",
                  input_sha256=a,packet=p,receipt=dict(schema="daedalus.beta_run_receipt.v1",
                  track="app",run_id="synthetic",input_sha256=a,output_sha256=b,status="completed",
                  build="test",preset="test",receipt_reference="test",elapsed_seconds=1,
                  quoted_credits=2,posted_debit=1))
    attested = completion(record)
    rows = {r["case_id"]:r for r in plan(134217728,attested_sha256=[attested])["rows"]}
    assert rows["smoke"]["status"] == "already_attested_complete"
    assert rows["roller"]["status"] == "candidate"

def test_failed_control_does_not_unlock_successors():
    record = fixture()
    record["control_pass_verified"] = False
    with pytest.raises(ValueError,match="control pass"):
        completion(record)


@pytest.mark.parametrize("failure", [
    {"passes_section_screen": False},
    {"status": "outside_screen"},
    {"sections": [{"status": "review_correspondence"}]},
    {"sections": [{"status": "review_count"}]},
    {"sections": [{"passes_section_screen": False}]},
    {"sections": []},
])
def test_manual_pass_cannot_override_failed_local_measurement(failure):
    record = fixture()
    record["packet"]["measurement"].update(failure)
    with pytest.raises(ValueError, match="local screen"):
        completion(record)


def test_stress_nested_failures_cannot_unlock_successors():
    from copy import deepcopy
    from scripts.bind_app_control_completion import stress_contradicted

    a, b = "a"*64, "b"*64
    measurement = dict(source_sha256=a, supplied_sha256=b,
                       geometry_screen=dict(status="within_screen", tolerance_mm=.1, max_abs_mm=.01),
                       texture=dict(pixels_above_tolerance=0),
                       geometry=dict(sha256=b, probes=289, missing=0, ambiguous=0,
                                     source_comparison=dict(source_sha256=a, paired=289, max_abs_mm=.01)))
    assert not stress_contradicted(measurement)
    for section, key, value in (("texture", "pixels_above_tolerance", 1),
                                ("geometry", "missing", 1),
                                ("geometry", "ambiguous", 1),
                                ("geometry", "sha256", "c"*64)):
        changed = deepcopy(measurement)
        changed[section][key] = value
        assert stress_contradicted(changed)
    changed = deepcopy(measurement)
    changed["geometry"]["source_comparison"]["paired"] = 288
    assert stress_contradicted(changed)
    changed = deepcopy(measurement)
    changed["geometry"]["source_comparison"]["max_abs_mm"] = 2.
    changed["geometry_screen"]["max_abs_mm"] = 2.
    assert stress_contradicted(changed)
    changed = deepcopy(measurement)
    del changed["geometry_screen"]
    assert stress_contradicted(changed)


def test_stress_texture_requires_measured_complete_zero_exceedances():
    from scripts.bind_app_control_completion import stress_contradicted

    m = dict(schema="daedalus.app_texture_minification_return.v1", status="measured",
             pixels_above_tolerance=0)
    assert not stress_contradicted(m)
    assert stress_contradicted(dict(m, pixels_above_tolerance=3))
    assert stress_contradicted(dict(m, status="unresolved"))
    assert stress_contradicted(dict(schema=m["schema"], status="measured"))


def test_optional_registration_cannot_override_failed_spatial_screen():
    from scripts.bind_app_control_completion import registration_contradicted

    good = dict(status="measured", requested_probes=289, paired_probes=289,
                probes_above_rgb_tolerance=0, max_height_delta_mm=.02, height_tolerance_mm=.1)
    assert not registration_contradicted(good)
    for change in (dict(status="review_incomplete"), dict(paired_probes=288),
                   dict(probes_above_rgb_tolerance=1), dict(max_height_delta_mm=.11),
                   dict(max_height_delta_mm=float("inf"), height_tolerance_mm=float("inf"))):
        assert registration_contradicted(dict(good, **change))


def test_real_spatial_height_failure_blocks_manual_completion():
    import io
    import trimesh
    from scripts.audit_app_stress_texture import reference
    from scripts.audit_app_spatial_texture import compare
    from scripts.bind_app_control_completion import registration_contradicted

    name = "surface-128-512.glb"
    blob = reference(name)
    scene = trimesh.load_scene(io.BytesIO(blob), file_type="glb", process=False)
    mesh = next(iter(scene.geometry.values()))
    vertices = mesh.vertices.copy()
    vertices[:, 2] += .001
    mesh.vertices = vertices
    registration = compare(name, scene.export(file_type="glb"), 2)
    assert registration["status"] == "measured"
    assert registration["max_height_delta_mm"] > registration["height_tolerance_mm"]
    assert registration_contradicted(registration)
