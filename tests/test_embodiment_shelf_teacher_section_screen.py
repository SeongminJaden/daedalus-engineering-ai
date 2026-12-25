import hashlib
import json
import numpy as np
import pytest
from projects.manipulator import embodiment_shelf_teacher_section_screen as study


def test_pinned_states_and_dynamic_witness_parity():
    r=json.loads(study.ARCHIVE.read_bytes())
    raw=study.source.ARCHIVE.read_bytes()
    assert hashlib.sha256(raw).hexdigest()==study.SHA
    source=json.loads(raw)["second"]["run"]
    assert r["source_trace_sha256"]==source["trace_sha256"]
    assert r["revised_tracking"] is None and r["source_status"]=="failed"
    original=r["cases"]["3.5"]
    for k in ("stress_pa","displacement_m"):
        witness=original["prescribed_peaks"][k]
        archived=source["metrics"]["peaks"][k]
        assert (witness["tick"],witness["side"])==(archived["tick"],archived["side"])
        assert witness[k]==pytest.approx(archived[k],rel=1e-12)
    assert min(s["min_gap_mm"] for s in original["stationary"])==source["min_gap_mm"]


def test_actual_mass_inertia_and_matched_samples():
    r=json.loads(study.ARCHIVE.read_bytes())
    assert len(r["state_samples"])==17
    for gauge,case in r["cases"].items():
        props=case["properties"]; b=props["beam"]
        t=float(gauge)/1000
        assert b["mass_kg"]==pytest.approx(2700*b["length_m"]*(.04*.08-(.04-2*t)*(.08-2*t)))
        assert [s["q_rad"] for s in case["stationary"]]==[s["q_rad"] for s in r["state_samples"]]
        assert all(s["pair_count"]==10 for s in case["stationary"])
        pts=case["prescribed_samples"]
        assert len(pts)==32
        assert {(s["tick"],s["side"]) for s in pts}=={(i,"right") for i in range(16)}|{(i,"left") for i in range(1,17)}
        for s in pts:
            assert s["peak_abs_torque_nm"]==max(map(abs,s["torque_nm"]))
    a,b=(r["cases"][k]["properties"] for k in ("3.5","4.0"))
    assert a["design_sha256"]!=b["design_sha256"]
    assert all(np.diag(b["com_inertia_kg_m2"])>np.diag(a["com_inertia_kg_m2"]))
