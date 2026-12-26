import math
import pytest
from projects.manipulator import embodiment_station_joint_work as study


def test_signed_work_and_rms_use_applied_command_and_actual_coordinates():
    rows=[]
    for i,(q,tau,t) in enumerate(((0,2,0),(1,-1,.25),(3,None,1))):
        cmd=None if tau is None else dict(applied_nm=[tau]+[0]*5,requested_nm=[100.]*6)
        rows.append(dict(q_rad=[q]+[0]*5,reference_q_rad=[200.]*6,tick=i,time_s=t,command=cmd))
    run=dict(trace=rows,trace_sha256=study.digest(rows),checks=dict(completed=True),stop=None,ticks=2)
    m=study.summarize(run)["metrics"]
    assert m["net_j"]==0 and m["positive_interval_j"]==m["absorbed_interval_j"]==2
    assert m["axes"][0]["rms_applied_nm"]==math.sqrt(1.75)
    assert study.summarize(dict(run,stop="partial"))["metrics"] is None
    rows[-1]["command"]=rows[0]["command"]
    with pytest.raises(ValueError,match="digest"):
        study.summarize(run)
    with pytest.raises(ValueError,match="terminal command"):
        study.summarize(dict(run,trace_sha256=study.digest(rows)))


def test_deduplication_and_work_balance():
    r=study.audit()
    assert len(r["unique_traces"])==8 and len(r["rows"])==4
    assert len({tuple(row["commissioning"]) for row in r["rows"]})==2
    for trace in r["unique_traces"].values():
        m=trace["metrics"]
        assert m["net_j"]==pytest.approx(m["positive_interval_j"]-m["absorbed_interval_j"])
        assert all(a["rms_applied_nm"]>=0 for a in m["axes"])


def test_pinned_work_archive():
    import hashlib
    from pathlib import Path

    path = Path(__file__).resolve().parents[1] / "docs/physical_ai/embodiment-station-joint-work-v1.json"
    raw = path.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == "3a841a0e1b1e6af8c63cc3a2a45e18a0c6685b645321d4894cb44a95a3c82cb9"
    assert study.cover.io.choice.encoded(study.audit()).encode() == raw
