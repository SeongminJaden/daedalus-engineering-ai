import json

from projects.manipulator import embodiment_wall_profile_evidence_v6 as s


def test_new_batch_uses_station01_upper():
    assert s.BATCH.station == "panel_rows-01"
    assert s.BATCH.wall_mm == 5.98
    assert s.BATCH.cells == (("matched", .5), ("torque_only", 0.))


def test_checkpoint_changed_only_new_coordinates_and_preserved_trial_inputs():
    parent = s.v1.ref.frozen(s.BATCH.parent_file, s.BATCH.parent_sha)
    primary = s.v1.ref.frozen(s.PRIMARY_FILE, s.PRIMARY_SHA)
    result = s.study()
    assert result == json.loads((s.v1.ref.ROOT / "embodiment-wall-profile-evidence-v6.json").read_bytes())
    changes = [r for p, r in zip(parent["records"], result["records"], strict=True) if p != r]
    assert {(r["station"], r["wall_mm"], r["assignment"], r["velocity_phase"]) for r in changes} == {
        ("panel_rows-01", 5.98, name, phase) for name, phase in s.BATCH.cells}
    assert result["counts"]["unknown"] == 2
    assert all(r["status"] != "unknown" for r in result["records"] if r["station"] == "panel_rows-01")
    assert primary["fractions"] == parent["fractions"] and primary["limits"] == parent["limits"]
    for case in primary["cases"]:
        r = s.v1.query(result, "panel_rows-01", 5.98, case["assignment"], case["velocity_phase"])
        assert case["torque_wall_mm"] == 5.98
        assert case["predictor_and_estimator_wall_mm"] == (5.98 if case["assignment"] == "matched" else 5.96)
        assert r["source_sha256"] == s.PRIMARY_SHA and r["metrics"] == s.v1.midpoint.metrics(case["trial"])
        assert (r["status"] == "pass") == case["verdict"]["all_pass"]
