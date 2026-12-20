import json

from projects.manipulator import embodiment_wall_profile_evidence_v5 as s


def test_new_trials_use_station02_and_midpoint_readings(monkeypatch):
    m = s.midpoint
    monkeypatch.setattr(m.runner.transfer.bias.prior.pilot, "simulate", lambda n, **kw: kw)
    for name, origin in m.CELLS:
        args = m.runner.replay((name, origin), fractions=[1.], wall_mm=5.96,
                               task_id=m.TASK, task_sha=m.TASK_SHA, cells=m.CELLS)
        assert args["task_id"] == "panel_rows-02" and args["velocity_phase"] == origin
        assert args["wall_mm"] == 5.96
        assert args.get("indicated_mm", 5.96) == (5.96 if name == "matched" else 5.94)
        assert args.get("torque_matches_physical", False) == (name == "torque_only")


def test_two_new_records_and_complete_midpoint():
    parent = s.v1.ref.frozen(s.BATCH.parent_file, s.BATCH.parent_sha)
    primary = s.v1.ref.frozen(s.PRIMARY_FILE, s.PRIMARY_SHA)
    current = s.study()
    assert current == json.loads((s.v1.ref.ROOT / "embodiment-wall-profile-evidence-v5.json").read_bytes())
    changes = [r for p, r in zip(parent["records"], current["records"], strict=True) if p != r]
    assert {(r["station"], r["wall_mm"], r["assignment"], r["velocity_phase"]) for r in changes} == {
        ("panel_rows-02", 5.96, name, phase) for name, phase in s.midpoint.CELLS}
    assert current["counts"]["unknown"] == 4
    assert all(r["status"] != "unknown" for r in current["records"] if r["wall_mm"] == 5.96)
    for c in primary["cases"]:
        r = s.v1.query(current, "panel_rows-02", 5.96, c["assignment"], c["velocity_phase"])
        assert r["source_sha256"] == s.PRIMARY_SHA and r["metrics"] == s.v1.midpoint.metrics(c["trial"])
        assert (r["status"] == "pass") == c["verdict"]["all_pass"]
