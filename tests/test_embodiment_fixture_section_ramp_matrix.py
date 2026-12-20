import json

from projects.manipulator import embodiment_fixture_section_ramp_matrix as s


def test_missing_cells_use_uniform_policy(monkeypatch):
    monkeypatch.setattr(s,"run_case",lambda updates,**kw:(updates,kw["task_id"],kw["velocity_phase"]))
    assert all(s.simulate(cell)==(4,*cell) for cell in s.MISSING)
    assert len(set(s.MISSING))==3 and ("panel_rows-01",.5) not in s.MISSING


def test_ramp_matrix_controls_and_coverage():
    d=json.loads((s.ref.ROOT/"embodiment-fixture-section-ramp-matrix-v1.json").read_bytes())
    old=s.ref.frozen("embodiment-fixture-section-ramp-v1.json",s.RAMP_SHA)
    assert len(d["cases"])==4
    for c in d["cases"]:
        assert c["sample_count"]==768 and c["matched_prefix_ticks"]==98
        assert c["reused_ramp"]==((c["task_id"],c["velocity_phase"]) not in s.MISSING)
        if c["reused_ramp"]:
            for key in ("immediate","ramp"):
                assert c[key]==s.metrics(old[key]["run"],old[key]["structure"])
        for key in ("immediate","ramp"):
            r=c[key]
            assert r["support_passes"]==(r["minimum_stiffness_nm_rad"]<=d["support_nm_rad"])
            assert r["status"]=="completed" and all(n>=0 for n in r["clip_counts"])
    for task in ("panel_rows-01","panel_rows-02"):
        a,b=(c for c in d["cases"] if c["task_id"]==task)
        assert a["prefix_sha256"]==b["prefix_sha256"] and a["raw_history_sha256"]==b["raw_history_sha256"]
