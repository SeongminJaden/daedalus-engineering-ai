import hashlib
import math

import pytest

from projects.manipulator import embodiment_probe_mount_section_pair as pair


@pytest.fixture(scope="module")
def report():
    return pair.audit()


def test_crossed_roster_and_equal_mass(report):
    assert {(c["form"],c["base_x_mm"]) for c in report["cases"]}=={
        (form,x) for form in ("rectangle","square") for x in (0,-50)}
    assert len(report["cases"])==4 and report["eligible_options"]==[]
    for c in report["cases"]:
        w,h,t=[x/1000 for x in report["sections_mm"][c["form"]]]
        props=c["properties"]["beam"]
        area=w*h-(w-2*t)*(h-2*t)
        assert math.isclose(2700*props["length_m"]*area,props["mass_kg"],rel_tol=1e-12)
        assert math.isclose(c["assembly_mass_kg"],1.320053964,abs_tol=1e-12)
        if c["form"]=="square":
            assert math.isclose(props["ei_y_nm2"],props["ei_z_nm2"],rel_tol=1e-12)


def test_common_configurations_and_failed_gates(report):
    for offset in (0,-50):
        donor,changed=[c for c in report["cases"] if c["base_x_mm"]==offset]
        for left,right in zip(donor["rows"],changed["rows"],strict=True):
            assert left["q_sha256"]==right["q_sha256"] and right["world_position_error_m"]<1e-10
            assert right["screen"]["stress_pa"]>left["screen"]["stress_pa"]>95000
            assert len(right["screen"]["pairs"])==10
    assert all(p["status"]=="positive_gap" for p in changed["rows"][1]["screen"]["pairs"])
    encoded=pair.prior.seat.data.dataset.prior.encoded(report).encode()
    assert hashlib.sha256(encoded).hexdigest()=="0adaed26336a583ff5d6c469d26e07f4d4b9448975a81c71389b0117655db11f"
