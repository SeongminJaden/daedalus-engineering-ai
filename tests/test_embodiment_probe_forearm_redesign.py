import hashlib
import math

import pytest

from projects.manipulator import embodiment_probe_forearm_redesign as study


@pytest.fixture(scope="module")
def report():
    return study.audit()


def test_geometry_mass_and_axis_stiffness(report):
    arms=report["designs"]
    for name,(w,h,t) in study.SECTIONS.items():
        b=arms[name]["properties"]["beam"]
        w,h,t=[v/1000 for v in (w,h,t)]
        area=w*h-(w-2*t)*(h-2*t)
        assert math.isclose(area*b["length_m"]*2700,b["mass_kg"],rel_tol=1e-12)
        moment=(w*h**3-(w-2*t)*(h-2*t)**3)/12
        assert math.isclose(b["modulus_pa"]*moment,b["ei_z_nm2"],rel_tol=1e-12)
    assert arms["donor"]["mass_kg"]==arms["narrow_tall"]["mass_kg"]
    assert arms["donor"]["properties"]["com_inertia_kg_m2"]!=arms["narrow_tall"]["properties"]["com_inertia_kg_m2"]


def test_pose_parity_and_retained_stock_stress_failures(report):
    controls,candidates=[report["designs"][name]["rows"] for name in ("donor","narrow_tall")]
    for control,candidate in zip(controls,candidates,strict=True):
        assert candidate["donor_q_sha256"]==control["donor_q_sha256"]
        row=candidate["screen"]
        assert set(k for k,v in row["checks"].items() if not v)=={"nonadjacent_stock","stress"}
        overlap,=[p for p in row["pairs"] if p["common_volume_mm3"]>0]
        assert overlap["pair"]==["base_column","forearm"]
        assert row["stress_pa"]>report["selection_caps"]["stress_pa"]
    assert report["eligible_designs"]==[]
    output=study.prior.seat.data.dataset.prior.encoded(report).encode()
    assert hashlib.sha256(output).hexdigest()=="4c51eb99075267aebcfbd8d465e7dcbb785e4c0f434641e4f7d50c25a575abfd"
