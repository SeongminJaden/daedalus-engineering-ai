import json
import numpy as np
import pytest
from projects.manipulator import embodiment_bayonet_second_mark_duration as study


def test_regeneration():
    data=json.dumps(study.audit(),sort_keys=True,separators=(",",":"),allow_nan=False)+"\n"
    assert data.encode()==study.ARCHIVE.read_bytes()


def test_earliest_fully_assessed_passing_or_none():
    rows=[dict(ticks=t,gates=dict.fromkeys(study.GATES,True)) for t in reversed(study.TICKS)]
    assert study.select(rows)==32
    rows[-1]["gates"].pop("tracking")
    assert study.select(rows)==48
    for r in rows:
        r["gates"]["unclipped"]=False
    assert study.select(rows) is None
    with pytest.raises(ValueError):
        study.select(rows[1:])


def test_pinned_start_endpoint_actual_clamping_and_selection():
    d=json.loads(study.ARCHIVE.read_bytes())
    old=study.source.radial.previous.pinned(study.second.ARCHIVE,study.SHA)
    assert d["decision"]==old["second_mark"]["decision"]
    for r in d["rows"]:
        run=r["run"]
        trace=run["trace"]
        assert study.prep.baseline.parity.state(trace[0])==old["start"]
        assert trace[-1]["reference_q_rad"]==old["second_mark"]["ik"]["retarget_q_rad"]
        assert study.source.digest(trace)==run["trace_sha256"]
        assert r["original_deadline_error_m"]==trace[16]["error_m"]
        peaks=[]
        for row in trace:
            c=row["command"]
            if c:
                np.testing.assert_array_equal(c["applied_nm"],np.clip(c["requested_nm"],-3.5,3.5))
                peaks.append(max(map(abs,c["requested_nm"])))
        assert len(peaks)==r["ticks"] and max(peaks)==run["peak_requested_nm"]
        assert sum(p>3.5 for p in peaks)==run["clipped_commands"]
        assert r["gates"]["unclipped"]==(max(peaks)<=3.5)
    selected=study.select(d["rows"])
    release=next((study.prep.baseline.parity.state(r["run"]["trace"][-1]) for r in d["rows"] if r["ticks"]==selected),None)
    assert selected==d["selected_ticks"] and release==d["placement_release"]
    assert d["posture_transition"] is d["contact"] is None
