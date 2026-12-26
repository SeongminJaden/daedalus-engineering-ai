import pytest
from projects.manipulator import embodiment_station_design_cover as study


def test_single_and_mixed_station_assignments():
    a=study.audit()
    uniform,single,mixed=[a["cases"][n] for n in ("uniform","station_limits_single","station_limits_mixed")]
    assert uniform["selection"]["assignments"]=={"indicator":"3.6","relay":"3.6"}
    assert single["selection"] is None and single["status"]=="no_cover"
    assert single["rows"]["indicator"]["3.6"]["margins"]["task_stress_pa"]<0
    assert single["rows"]["relay"]["3.66"]["margins"]["mass_kg"]<0
    assert mixed["selection"]["assignments"]=={"indicator":"3.66","relay":"3.6"}
    assert mixed["selection"]["sum_station_assembly_mass_kg"]==pytest.approx(2.3429166563323074)


def test_missing_station_evidence_never_authorizes_assignment():
    a=study.audit()
    limits=a["cases"]["station_limits_mixed"]["limits"]
    del a["records"]["indicator"]["3.66"]
    result=study.cover(a["records"],limits,("3.66","3.6"),2)
    assert result["status"]=="unresolved" and result["selection"] is None
    assert result["rows"]["indicator"]["3.66"]["trace_sha256"] is None


def test_single_design_limit_is_inclusive_and_invalid_caps_rejected():
    a=study.audit()
    vals=a["records"]["indicator"]["3.6"]["metrics"].copy()
    r=study.cover(a["records"],{"indicator":vals},("3.6",),1)
    assert r["status"]=="observed_cover"
    assert all(v==0 for v in r["rows"]["indicator"]["3.6"]["margins"].values())
    with pytest.raises(ValueError):
        study.cover(a["records"],{"indicator":dict(vals,mass_kg=float("nan"))},("3.6",),1)


def test_reproduces_pinned_decision_archive():
    import hashlib
    from pathlib import Path

    path = Path(__file__).resolve().parents[1] / "docs/physical_ai/embodiment-station-design-cover-v1.json"
    raw = path.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == "d5cd62612f95648015ae42d06b0faad601cb53d44834bf36e313673f0abb2bca"
    assert study.io.choice.encoded(study.audit()).encode() == raw
