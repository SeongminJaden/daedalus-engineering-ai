import json
import numpy as np
import pytest
from projects.manipulator import embodiment_bayonet_mark_duration_choice as study


def test_regeneration():
    raw = json.dumps(study.audit(),sort_keys=True,separators=(",",":"),allow_nan=False)+"\n"
    assert raw.encode() == study.ARCHIVE.read_bytes()


def test_selection_refuses_missing_and_never_credits_partial_evidence():
    rows = [dict(ticks=t,gates=dict.fromkeys(study.GATES,True)) for t in reversed(study.TICKS)]
    assert study.select(rows)==40
    rows[-1]["gates"].pop("unclipped")
    assert study.select(rows)==48
    for row in rows:
        row["gates"]["tracking"] = False
    assert study.select(rows) is None
    with pytest.raises(ValueError):
        study.select(rows[:-1])


def test_paired_start_references_and_actual_clips():
    d=json.loads(study.ARCHIVE.read_bytes())
    parent=study.parent.source.radial.previous.pinned(study.parent.ARCHIVE,study.SHA)
    prefix=study.parent.source.radial.previous.pinned(study.parent.mark.prep.ARCHIVE,d["prefix_sha256"])
    for row in d["rows"]:
        run=row["run"]
        trace=run["trace"]
        assert study.parent.mark.prep.baseline.parity.state(trace[0])==prefix["release"]
        assert trace[-1]["tick"]==row["ticks"] and trace[-1]["reference_q_rad"]==parent["end_q_rad"]
        assert study.parent.source.digest(trace)==run["trace_sha256"]
        cmds=[r["command"] for r in trace if r["command"]]
        cap=d["limits"]["torque_cap_nm"]
        peaks=[max(map(abs,c["requested_nm"])) for c in cmds]
        for c in cmds:
            np.testing.assert_array_equal(c["applied_nm"],np.clip(c["requested_nm"],-cap,cap))
        assert max(peaks)==run["peak_requested_nm"]
        assert sum(p>cap for p in peaks)==run["clipped_commands"]
        assert row["gates"]["unclipped"]==(max(peaks)<=cap)
    selected=study.select(d["rows"])
    assert selected==d["selected_ticks"]
    expected=next((r["run"]["trace"][-1] for r in d["rows"] if r["ticks"]==selected),None)
    assert d["handoff"]==(study.parent.mark.prep.baseline.parity.state(expected) if expected else None)
    assert d["contact"] is None
