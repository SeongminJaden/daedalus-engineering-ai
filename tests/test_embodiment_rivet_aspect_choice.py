import json
import pytest
from projects.manipulator import embodiment_rivet_aspect_choice as study


def test_archive_regeneration():
    data = study.audit()
    assert (json.dumps(data,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()==study.ARCHIVE.read_bytes()


def test_envelope_equal_mass_and_complementary_stiffness():
    data = json.loads(study.ARCHIVE.read_text())
    assert not study.constraints((65,55,4))
    assert not study.constraints((40,80,3.5))
    for c in data["cases"].values():
        w,h,t = [x/1000 for x in c["dimensions_mm"]]
        beam = c["beam"]
        area = w*h-(w-2*t)*(h-2*t)
        assert area*1e6 == pytest.approx(896)
        assert beam["mass_kg"] == pytest.approx(2700*area*beam["length_m"])
        moments = [(w*h**3-(w-2*t)*(h-2*t)**3)/12,(h*w**3-(h-2*t)*(w-2*t)**3)/12]
        assert sorted([beam["ei_y_nm2"],beam["ei_z_nm2"]])==pytest.approx(sorted(m*beam["modulus_pa"] for m in moments))


def test_paired_cases_and_static_versus_execution():
    data=json.loads(study.ARCHIVE.read_text())
    cases=data["cases"]
    baseline=cases["40x80x4"]["rows"]
    for case in cases.values():
        assert [r["q_sha256"] for r in case["rows"]]==[r["q_sha256"] for r in baseline]
        assert len(case["rows"])==6 and all(len(r["pairs"])==10 for r in case["rows"])
    assert [k for k,c in cases.items() if c["eligible"]]==["40x80x4","50x70x4"]
    assert study.select(cases)==data["choice"]=="40x80x4"
    assert data["commissioned_rivet"]["evidence"]["reasons"]==["stress_budget"]
    assert study.select({k:dict(v,eligible=False) for k,v in cases.items()}) is None
