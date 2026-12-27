import json
import math
import os
from pathlib import Path
import pytest


@pytest.fixture(scope="module")
def report():
    from projects.manipulator import embodiment_heavy_return_transfer as study
    path=os.environ.get("HEAVY_RETURN_ARCHIVE")
    return json.loads(Path(path).read_bytes()) if path else study.audit()


def test_matched_clock_own_states_and_comparative_stress(report):
    from projects.manipulator import embodiment_heavy_return_transfer as study
    p=report["protocol"]
    light=study.io.pinned(study.gate.PARENT)
    for k in ("payload_kg","ticks","rates_hz","caps","limits","revised_batch_s","peak_cap_nm","rms_cap_nm"):
        assert p[k]==light["protocol"][k]
    assert all(p[k]!=light["protocol"][k] for k in ("identity","start","target","start_trace","next_trace"))
    assert study.io.digest(p)==report["protocol_sha256"]
    d=next(d for d in study.io.pinned(study.control.prior.RESET)["rows"] if d["wall_mm"]==3.66)
    assert p["start"]==study.control.state(d["result"]["run"]["trace"][-1])
    assert p["target"]==d["release"]
    assert report["stress_change_vs_light_pa"]==pytest.approx(report["run"]["stress_pa"]-light["run"]["stress_pa"])


def test_actual_return_exposure_and_authorization(report):
    from projects.manipulator import embodiment_heavy_return_transfer as study
    r,p,a=report["run"],report["protocol"],report["assessment"]
    assert study.control.state(r["trace"][0])==p["start"]
    assert max(s["stress_pa"] for s in r["beam"])==r["stress_pa"]
    tau=[s["command"]["applied_nm"][1] for s in r["trace"][:-1]]
    assert a["shoulder_rms_nm"]==pytest.approx(math.sqrt(math.fsum(x*x for x in tau)/len(tau)))
    exact=study.control.state(r["trace"][-1])==p["target"]
    assert a["exact_next_start"]==exact
    assert report["authorization"]["archived_execution_reusable"]==(all(a["checks"].values()) and exact)
