import json
from projects.manipulator import embodiment_fixture_section_ramp_wall as s


def test_replay_routes_distinct_actual_and_controller_dimensions(monkeypatch):
    def replay(updates, *, dims, controller_dims, observe, velocity_phase):
        assert velocity_phase==.5
        assert updates==4 and dims==(80,100,5.9) and controller_dims==(80,100,6)
        return {"test":True}
    monkeypatch.setattr(s,"run_case",replay)
    assert s.measure(5.9)["outcome"]=={"test":True}


def test_nominal_reproduced_and_endpoints_have_distinct_inertia_and_tracks():
    data=json.loads((s.ref.ROOT/"embodiment-fixture-section-ramp-wall-v1.json").read_bytes())
    rows=data["cases"]
    assert [c["plant_section_mm"][2] for c in rows]==[5.9,6.,6.1]
    nominal=s.ref.frozen("embodiment-fixture-section-ramp-v1.json",s.RAMP_SHA)["ramp"]
    assert rows[1]["outcome"]==nominal
    assert len({r["outcome"]["prefix_sha256"] for r in rows})==3
    masses=[r["outcome"]["structure"]["mass_kg"] for r in rows]
    assert masses[0]<masses[1]<masses[2]
    for row in rows:
        run=row["outcome"]
        assert row["plant_section_mm"]==run["structure"]["width_height_wall_mm"]==run["run"]["width_height_wall_mm"]
        assert run["sample_count"]==768
        assert (row["peaks"]["displacement_m"]["displacement_m"]<=data["budget_m"])==(run["structure"]["minimum_nm_rad"]<=s.SUPPORT)
