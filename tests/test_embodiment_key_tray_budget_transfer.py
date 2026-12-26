from copy import deepcopy
import hashlib
import math
import pytest
from projects.manipulator import embodiment_key_tray_budget_transfer as study


def sources():
    return (study.io.pinned(study.io.ROOT/study.target.CHOICE,study.DEV_SHA),
            study.io.pinned(study.io.ROOT/"embodiment-key-tray-dataset-v1.json",study.target.EXPORT_SHA))


def test_boundaries_against_direct_archived_phase_peaks():
    dev,data=sources()
    report=study.audit()
    assert hashlib.sha256(study.io.prior.encoded(report).encode()).hexdigest()=="e877700079021fe02d23205d94061c6c8adc0feab17296b381ccc0876f658391"
    for h,n in [("prefix",1),("full",2)]:
        base=dev["scenarios"][h]["registered"]["candidates"]
        for interval in report["evaluated"][h]:
            lo,hi=interval["lower_inclusive_pa"],interval["upper_pa"]
            for cap in {lo,max(lo,math.nextafter(hi,-math.inf))}:
                dev_ok=[w for w,c in base.items() if all(
                    not t["missing"] and t["measured"]["stress_pa"]<=cap
                    for t in c["by_task"].values())]
                expected=min(dev_ok,key=lambda w:data["cases"][w]["mass_kg"],default=None)
                assert interval["result"]["frozen_choice"]==expected
                for w,c in data["cases"].items():
                    phases=[c["phases"][k] for k in ("movement","hold",*[f"mark_{i+1}" for i in range(n)])]
                    peak=max(p["metrics"]["stress_pa"] for p in phases if p["metrics"])
                    status="ineligible" if peak>cap else "unknown" if any(p["metrics"] is None for p in phases) else "feasible"
                    assert interval["result"]["candidate_status"][w]==status


def test_missed_coverage_regret_and_censoring():
    r=study.audit()["evaluated"]
    missed=[i for i in r["prefix"] if i["result"]["missed_observed_feasible"]]
    assert len(missed)==1
    assert missed[0]["upper_pa"]-missed[0]["lower_inclusive_pa"]==pytest.approx(225.077128)
    regrets=[i for i in r["prefix"] if i["result"]["mass_regret_kg"]]
    assert len(regrets)==1 and regrets[0]["result"]["mass_regret_kg"]==pytest.approx(.00815341015)
    assert all(i["result"]["frozen_choice"] is None for i in r["full"])
    assert r["full"][-1]["result"]["candidate_status"]["4.0"]=="unknown"


def test_target_cannot_change_selection_and_wrong_lineage_rejected():
    dev,data=sources()
    frozen=study.freeze(dev)
    altered=deepcopy(data)
    altered["cases"]["4.1"]["release_sha256"]="0"*64
    with pytest.raises(ValueError,match="release"):
        study.evaluate(frozen,altered)
    altered=deepcopy(dev)
    altered["scenarios"]["prefix"]["registered"]["candidates"]["4.0"]["by_task"]["key_tray"]={}
    with pytest.raises(ValueError,match="development task"):
        study.freeze(altered)
    assert frozen==study.freeze(dev)
