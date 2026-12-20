import json
import inspect
from projects.manipulator import embodiment_fixture_section_replication as s


def test_row02_default_and_row01_flags(monkeypatch):
    assert inspect.signature(s.trial).parameters["task_id"].default=="panel_rows-02"
    calls=[]
    def simulate(dims,**kw):
        calls.append((dims,kw))
        return {}
    monkeypatch.setattr(s,"trial",simulate)
    for geometry in (False,True):
        s.replay(geometry)
    for i,(dims,kw) in enumerate(calls):
        assert dims==s.SECTIONS[-1] and kw["task_id"]=="panel_rows-01"
        assert kw["predictor_uses_plant"] and kw["torque_uses_plant"]
        assert kw["estimator_uses_plant"]==bool(i)


def test_archive_pairs_raw_history_and_retains_qualification():
    d=json.loads((s.ref.ROOT/"embodiment-fixture-section-replication-v1.json").read_bytes())
    a,b=d["reference_estimator"],d["heavy_estimator"]
    assert 0<a["preupdate_samples"]==b["preupdate_samples"]<=98
    assert a["preupdate_trace_sha256"]==b["preupdate_trace_sha256"]
    for cell in (a,b):
        assert cell["assessment"]==s.assess(cell["run"],d["physical_payload_kg"])
    if d["paired"] is not None:
        assert d["paired"]==s.compare(a["run"],b["run"])
