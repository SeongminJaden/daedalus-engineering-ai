import json
import os
from pathlib import Path
import sys

import pytest


@pytest.fixture(scope="module")
def study():
    previous=sys.getrecursionlimit()
    try:
        sys.setrecursionlimit(max(previous,3000))
        from projects.manipulator import embodiment_indicator_load_retiming
    finally:
        sys.setrecursionlimit(previous)
    return embodiment_indicator_load_retiming


@pytest.fixture(scope="module")
def report(study):
    path=os.getenv("INDICATOR_RETIMING_REPORT")
    return json.loads(Path(path).read_bytes()) if path else study.audit()


def test_forecast_parity_and_sampled_deadlines(study,report):
    r=report["receipt"]
    prev=study.io.pinned(study.PARENT)
    base,=[row for row in prev["rows"] if row["selected"]]
    assert r["roster"][0]["forecast"]==base["forecast"] and r["release_sha256"]==base["handoff_sha256"]
    assert r["section_mm"]==base["section_mm"] and r["action"]==base["action"]
    assert r["payload_kg"]==.150 and r["selected_ticks"]==study.shortest(r["roster"])
    assert study.io.digest(r)==report["receipt_sha256"]
    for row in r["roster"]:
        f=row["forecast"]
        assert [s["time_s"] for s in f["samples"]]==[i/32 for i in range(row["ticks"]+1)]
        for key,cap in (("stress_pa",r["caps"]["stress_pa"]),("torque_nm",r["caps"]["requested_torque_nm"]),
                        ("displacement_m",r["limits"]["displacement_limit_m"])):
            expected=max(s[key] for s in f["samples"])
            assert f["samples"][f["governing"][key]][key]==expected
            assert f["margins"][key]==pytest.approx(cap-expected)
        assert f["allow"]==all(m>=0 for m in f["margins"].values())


def test_nullable_execution_and_failure_handling(study,report):
    flags=[dict(ticks=t,forecast={"allow":False}) for t in study.TICKS]
    assert study.shortest(flags) is None
    flags[1]["forecast"]["allow"]=flags[2]["forecast"]["allow"]=True
    assert study.shortest(flags)==48
    with pytest.raises(ValueError,match="roster"):
        study.shortest(flags[1:])
    r,run=report["receipt"],report["run"]
    if r["selected_ticks"] is None:
        assert report["assessment"] is None and run is None
    else:
        assert run["ticks"]==r["selected_ticks"]
        state={k:run["trace"][0][k] for k in study.source.base.STATE}
        assert study.io.digest(state)==r["release_sha256"] and study.io.digest(run["trace"])==report["assessment"]["trace_sha256"]
        assert report["assessment"]["passed"]==(all(run["checks"].get(k) is True for k in study.source.base.GATES)
            and run["peak_requested_nm"]<=r["caps"]["requested_torque_nm"] and run["stress_pa"]<=r["caps"]["stress_pa"]
            and r["identity"]["mass_kg"]<=r["caps"]["mass_kg"])
