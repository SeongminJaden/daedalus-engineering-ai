import json

import pytest

from projects.manipulator import embodiment_triangular_gauge_choice as subject


def test_reproduction():
    assert (json.dumps(subject.audit(),sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode() == subject.ARCHIVE.read_bytes()


def test_paired_evidence():
    d=json.loads(subject.ARCHIVE.read_text())
    parent=subject.source.radial.previous.pinned(subject.plate.ARCHIVE,d["source_sha256"])
    thin,thick=(d["gauges"][g] for g in ("3.5","4.0"))
    assert thin["geometry"]["design_sha256"] != thick["geometry"]["design_sha256"]
    assert thick["combined_mass_kg"] > thin["combined_mass_kg"]
    assert thick["closed_loop_source_sha256"] is None
    for i,case in parent["cases"].items():
        mode=case["modes"]["adapted"]
        run=case["executions"][mode["execution_key"]]["extended"]
        assert run["trace_sha256"]==d["inputs"][i]["trace_sha256"]
        thin_rows,thick_rows=(g["cases"][i]["samples"] for g in (thin,thick))
        assert len(thin_rows)==len(thick_rows)==48
        assert [(r["tick"],r["side"]) for r in thin_rows]==[(r["tick"],r["side"]) for r in thick_rows]
        for j,r in enumerate(thin_rows):
            assert r["stress_pa"]==pytest.approx(run["beam"][j]["stress_pa"],rel=1e-12)
            idx=r["tick"]-int(r["side"]=="incoming")
            assert r["required_nm"]==pytest.approx(run["trace"][idx]["command"]["applied_nm"],abs=1e-10)


def test_censored_and_failed():
    limits=dict(stress_limit_pa=1,displacement_limit_m=1,torque_cap_nm=1)
    row=dict(peak_stress_pa=1,peak_displacement_m=1,peak_required_nm=1,gap_lower_mm=.1)
    assert subject.select(dict(a=row,b=row,c=None),1,limits)=="unassessed"
    assert subject.select(dict(a=row,b=row,c=dict(row,gap_lower_mm=0)),1,limits)=="failed"
