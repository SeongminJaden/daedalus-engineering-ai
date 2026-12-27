import json
import os
from pathlib import Path
from projects.manipulator import embodiment_micrometer_wall_pair as study


def test_discrete_coverage():
    rows={"a":dict(route_native_pass=True,peak_stress_pa=2,peak_torque_nm=3)}
    assert study.decision(rows,["a","b"],2,3)["status"]=="unknown"
    assert study.decision(rows,["a","b"],1,3)["status"]=="fail"
    assert study.decision(rows,["a"],2,3)["status"]=="pass"


def test_matched_complete_routes():
    path=os.environ.get("MICROMETER_WALL_PAIR_REPORT")
    d=json.loads(Path(path).read_text()) if path else study.audit()
    s=d["samples"]
    assert s["3.59"]["start"]!=s["3.61"]["start"]
    if d["lower_forecast"]["allow"]:
        r=d["lower_run"]
        assert study.io.digest(r["trace"])==s["3.59"]["suffix_trace"]
        assert study.io.digest({k:r["trace"][0][k] for k in study.FIELDS})==s["3.59"]["start"]["release_sha256"]
        assert s["3.59"]["peak_stress_pa"]>=r["stress_pa"]
        assert s["3.59"]["peak_torque_nm"]>=r["peak_requested_nm"]
    else:
        assert d["lower_run"] is None
    assert d["decisions"]["with_center"]["per_wall"]["3.60"]=="unknown"
