import hashlib
import math

import pytest

from projects.manipulator import embodiment_drive_budget_boundaries as study


def test_boundaries_against_every_mark():
    report=study.audit()
    doc=study.dataset.pinned(study.SOURCE)
    ev=doc["evaluation"]
    for axis,points in report["inclusive_boundaries"].items():
        for pt in points:
            for label,cap in [("below",math.nextafter(pt["at"],0)),("at",pt["at"])]:
                caps={**report["one_axis_fixed_caps"],axis:cap}
                expected=[]
                for k,ident in doc["selection"]["candidates"].items():
                    eps=[e for e in ev["episodes"] if e["candidate"]==k]
                    if ident["mass_kg"]>caps["mass_kg"] or any(e["mark_ids"] is None for e in eps):
                        continue
                    marks=[ev["marks"][m] for e in eps for m in e["mark_ids"]]
                    if all(m["status"]=="passed" and m["peak_requested_nm"]<=caps["requested_torque_nm"]
                           and m["peak_stress_pa"]<=caps["stress_pa"] for m in marks):
                        expected.append(k)
                assert pt["eligible_"+label]==sorted(expected)
    assert hashlib.sha256(study.dataset.io.prior.encoded(report).encode()).hexdigest()==(
        "f26f02686bac05c7dcc54a57706c0b171189cce940e876a72a1ed4bc7849996f")


def test_censoring_and_limit_validation():
    d=study.audit()
    unknown=[r for k,r in d["requirements"].items() if k.endswith("/frozen")]
    assert all(len(r["missing"])==2 and r["required"]["stress_pa"] is None for r in unknown)
    for cap in (float("nan"),float("inf"),-1.):
        with pytest.raises(ValueError,match="finite"):
            study.inspect(d["requirements"],dict(d["one_axis_fixed_caps"],stress_pa=cap))


def test_wrong_source_mark_rejected():
    d=study.dataset.pinned(study.SOURCE)
    e=next(e for e in d["evaluation"]["episodes"] if e["mark_ids"])
    e["mark_ids"].reverse()
    with pytest.raises(ValueError,match="mark order"):
        study.requirements(e["candidate"],d["selection"]["candidates"][e["candidate"]],d["evaluation"])
