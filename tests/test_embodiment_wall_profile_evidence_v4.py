import json

from projects.manipulator import embodiment_wall_profile_evidence_v4 as s


def test_replay_assignments_and_station(monkeypatch):
    m=s.midpoint
    monkeypatch.setattr(m.runner.transfer.bias.prior.pilot,"simulate",lambda n,**kw:kw)
    for name,origin in m.CELLS:
        kw=m.runner.replay((name,origin),fractions=[1.],wall_mm=5.96,task_id=m.TASK,task_sha=m.TASK_SHA,cells=m.CELLS)
        assert kw["task_id"]=="panel_rows-01" and kw["wall_mm"]==5.96 and kw["velocity_phase"]==origin
        assert kw.get("indicated_mm",5.96)==(5.96 if name=="matched" else 5.94)


def test_checkpoint_changes_only_two_midpoint_rows_and_replays_each_outcome():
    prev=s.v1.ref.frozen(s.BATCH.parent_file,s.BATCH.parent_sha)
    source=s.v1.ref.frozen(s.PRIMARY_FILE,s.PRIMARY_SHA)
    rows=s.study()
    assert rows==json.loads((s.v1.ref.ROOT/"embodiment-wall-profile-evidence-v4.json").read_bytes())
    changed=[new for old,new in zip(prev["records"],rows["records"],strict=True) if old!=new]
    assert len(changed)==2 and rows["counts"]["unknown"]==6
    assert {(r["station"],r["wall_mm"],r["assignment"],r["velocity_phase"]) for r in changed}=={
        ("panel_rows-01",5.96,n,p) for n,p in s.midpoint.CELLS}
    for c in source["cases"]:
        r=s.v1.query(rows,"panel_rows-01",5.96,c["assignment"],c["velocity_phase"])
        assert r["metrics"]==s.v1.midpoint.metrics(c["trial"]) and r["source_sha256"]==s.PRIMARY_SHA
        assert (r["status"]=="pass")==c["verdict"]["all_pass"]
