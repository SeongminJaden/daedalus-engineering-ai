import json
import numpy as np
import pytest
from projects.manipulator import embodiment_tcp_contact_duration as duration


def test_regeneration_and_100ms_control():
    d=duration.audit()
    assert (json.dumps(d,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()==duration.ARCHIVE.read_bytes()
    old=json.loads(duration.motion.ARCHIVE.read_text())
    for w,runs in d["cases"].items():
        for r,p in zip(runs[-1]["samples"],old["cases"][w]["samples"],strict=True):
            for k in ("time_s","qd_rad_s","qdd_rad_s2","total_required_nm"):
                assert r[k]==p[k]


def test_quadratic_time_scaling_and_witness():
    d=json.loads(duration.ARCHIVE.read_text())
    for runs in d["cases"].values():
        fast,mid,slow=(np.array([r["total_required_nm"] for r in s["samples"]]) for s in runs)
        np.testing.assert_allclose(fast-slow,5*(mid-slow),atol=1e-12)
        for r in runs:
            witness=r["samples"][r["peak_index"]]
            assert r["peak_time_s"]==witness["time_s"]
            assert r["peak_shoulder_nm"]==max(abs(s["total_required_nm"][1]) for s in r["samples"])
            assert r["peak_force_n"]==pytest.approx(1.0812798785)


def test_missing_and_failed_gates_prevent_selection():
    c=json.loads(duration.ARCHIVE.read_text())["cases"]
    assert duration.select(c)["shortest_tested_ms"]==25
    del c["4.0"][0]["checks"]["force"]
    assert duration.select(c)["shortest_tested_ms"]==50
    for row in c["3.5"]:
        row["checks"]["shoulder"]=False
    assert duration.select(c)["shortest_tested_ms"] is None
    with pytest.raises(ValueError,match="duration"):
        duration.select(dict(c,**{"4.0":c["4.0"][:-1]}))
