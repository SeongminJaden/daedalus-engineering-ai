import json
from pathlib import Path
from statistics import median
import pytest
from projects.manipulator import embodiment_behavior_clone_detour_fit_timing as timing


def test_warmup_exclusion_and_deadline_comparison():
    reference=dict(estimate_kg=.25)
    calls=[]
    times=iter([0,20_833_333,30_000_000,50_833_334,80_000_000,140_000_000])
    def compute():
        calls.append(1)
        return reference
    result=timing.measure(compute,reference,lambda:next(times))
    assert len(calls)==4 and result["elapsed_ns"]==[20_833_333,20_833_334,60_000_000]
    assert result["trials_within_one_period"]==1
    assert result["median_ms"]==20.833334
    with pytest.raises(ValueError):
        timing.measure(lambda:{},reference)


def test_archive_identity_and_independent_summary():
    file=Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-behavior-clone-detour-fit-timing-v1.json"
    doc=json.loads(file.read_text())
    _,evidence=timing.prepare()
    assert doc["deterministic_evidence"]==evidence
    assert evidence["reproduced_fit"]["evaluations"]==25
    stats=doc["measured_timing"]
    values=stats["elapsed_ns"]
    assert len(values)==3 and all(n>0 for n in values)
    assert stats["median_ms"]==median(values)/1e6
    assert stats["median_periods"]==pytest.approx(median(values)*48/1e9)
    assert stats["trials_within_one_period"]==sum(n*48<=10**9 for n in values)
