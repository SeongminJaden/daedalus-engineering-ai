from copy import deepcopy
import json
import pytest
from projects.manipulator import embodiment_fixture_section_wall_recovery_matched as s


def low():
    return s.recovery.ref.frozen("embodiment-fixture-section-wall-recovery-v1.json",s.LOW_SHA)


def test_missing_failed_and_duplicate_cases():
    prior=low()
    matched=deepcopy(prior)
    matched["indicated_mm"]=5.90
    for r in matched["cases"]:
        r["indicated_mm"]=5.90
    matched["cases"][0]["passes_resized_support"]=False
    matched["cases"][1]["passes_resized_support"]=None
    result=s.reconcile(prior,matched)
    assert result["remaining_unassessed_cases"]==[(5.9,.5),(5.92,0.),(5.92,.5)]
    assert result["assessed_support_verdicts"][2]["passes"] is False
    matched["cases"][0]["velocity_phase"]=.5
    with pytest.raises(ValueError,match="Duplicate"):
        s.reconcile(prior,matched)


def test_recovery_archive_and_inputs(monkeypatch):
    d=json.loads((s.recovery.ref.ROOT/"embodiment-fixture-section-wall-recovery-matched-v1.json").read_bytes())
    assert d["remaining_unassessed_cases"]==[[5.92,0.],[5.92,.5]]
    assert all(r["archived_run_and_original_peaks_verified"] and r["passes_resized_support"] for r in d["cases"])
    assert all(r["resized_peaks"]["displacement_m"]["displacement_m"]<=d["budget_m"] for r in d["cases"])
    calls=[]
    monkeypatch.setattr(s.recovery,"run_case",lambda *args,**kwargs:calls.append(kwargs))
    for kw in ({},{"reading":5.90}):
        s.recovery.replay(0.,original_effective=1.,new_effective=2.,**kw)
    assert [c["controller_dims"] for c in calls]==[(80,100,5.88),(80,100,5.90)]
