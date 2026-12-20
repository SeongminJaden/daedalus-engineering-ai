import json

from projects.manipulator import embodiment_wall_profile_evidence_v7 as s


def test_extrema_ties_and_incomplete_metrics():
    row = dict(station="panel_rows-01", wall_mm=5.98, velocity_phase=0., assignment="matched",
               metrics=dict(transfer_rms_m=0., effective_margin_nm_rad=None, peak_displacement_m=1., forearm_mass_kg=1.))
    result = s.extrema([row, dict(row, velocity_phase=.5)])
    assert result["effective_margin_nm_rad"] is None
    assert len(result["forearm_mass_kg"]["witnesses"]) == 2


def test_completed_grid_and_station_extrema():
    parent = s.v1.ref.frozen(s.BATCH.parent_file, s.BATCH.parent_sha)
    primary = s.v1.ref.frozen(s.PRIMARY_FILE, s.PRIMARY_SHA)
    result = s.study()
    assert result == json.loads((s.v1.ref.ROOT / "embodiment-wall-profile-evidence-v7.json").read_bytes())
    changes = [r for p, r in zip(parent["records"], result["records"], strict=True) if p != r]
    assert {(r["station"], r["wall_mm"], r["assignment"], r["velocity_phase"]) for r in changes} == {
        ("panel_rows-02", 5.98, "matched", .5), ("panel_rows-02", 5.98, "torque_only", 0.)}
    assert result["counts"]["unknown"] == 0 and len(result["records"]) == 24
    assert primary["fractions"] == parent["fractions"] and primary["limits"] == parent["limits"]
    for station, summary in result["station_extrema"].items():
        rows = [r for r in result["records"] if r["station"] == station]
        assert len(rows) == 12
        for metric, extreme in summary.items():
            select = min if metric == "effective_margin_nm_rad" else max
            assert extreme["value"] == select(r["metrics"][metric] for r in rows)
            for w in extreme["witnesses"]:
                assert s.v1.query(result, **w)["metrics"][metric] == extreme["value"]
