import json
import os
from pathlib import Path
import pytest
from projects.manipulator import embodiment_frame_timing_transfer as study


def test_selection_excludes_transfer_and_requires_both_marks():
    rows=[dict(id=f"dowel_{i}",candidates={t:dict(passed=True,torque_nm=3.) for t in (16,24)}) for i in (1,2)]
    assert study.decision(rows)["body"]["selected"]==16
    rows[0]["candidates"][16]["passed"]=False
    assert study.decision(rows)["body"]["selected"]==24
    rows[1]["candidates"][24]["passed"]=False
    assert study.decision(rows)["body"]["selected"] is None
    rows[1]["id"]="ceramic"
    with pytest.raises(ValueError):
        study.decision(rows)


def test_receipt_and_physical_evidence():
    p=os.environ.get("FRAME_TIMING_REPORT")
    d=json.loads(Path(p).read_text()) if p else json.loads(study.io.io.prior.encoded(study.audit()))
    rows=[dict(r,candidates={int(k):v for k,v in r["candidates"].items()}) for r in d["development"]]
    assert study.decision(rows)==d["decision"]
    assert d["transfer_16"]["passed"] is False
    for r in [v for row in rows for v in row["candidates"].values()]+[d["transfer_selected"]]:
        if r is not None:
            assert r["passed"]==all(r["checks"].values())
            assert r["checks"]["stress_budget"]==(r["stress_pa"]<=92000.)
            assert r["checks"]["torque_budget"]==(r["torque_nm"]<=3.70)
