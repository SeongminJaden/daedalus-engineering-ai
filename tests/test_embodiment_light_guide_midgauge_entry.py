import hashlib
import math

import pytest

from projects.manipulator import embodiment_light_guide_midgauge_entry as study


@pytest.fixture(scope="module")
def output():
    return study.audit()


def test_geometry_and_loaded_trace(output):
    d=output
    rho=2700.
    old,new=[d[key] for key in ("donor_properties","candidate_properties")]
    length=old["beam"]["length_m"]
    def area(t):
        return .04*.08-(.04-2*t)*(.08-2*t)
    assert math.isclose(d["candidate"]["mass_kg"]-d["donor"]["mass_kg"],rho*length*(area(.0036)-area(.0035)))
    assert old["com_inertia_kg_m2"]!=new["com_inertia_kg_m2"]
    run=d["entry"]["run"]
    assert all(run["trace"][0][k]==d["start"][k] for k in study.baseline.STATE)
    assert len(run["trace"])==17
    assert max(x["stress_pa"] for x in run["beam"])==d["candidate"]["stress_pa"]
    assert d["identity"]["own_commissioning"] is None


def test_only_passing_actual_state_can_be_handoff(output):
    d=output
    row=d["candidate"]
    ok=all(row["checks"].values()) and all(v>=0 for v in row["budget_margins"].values())
    assert d["result"]["handoff"]==({k:d["entry"]["run"]["trace"][-1][k] for k in study.baseline.STATE} if ok else None)
    assert d["witness"]["decision"] is None
    assert hashlib.sha256(study.baseline.adapter.io.io.prior.encoded(d).encode()).hexdigest()==REPORT_SHA


REPORT_SHA="0a99f24320788fe7d3ccf4e771b4f7b25979e3dd63230d41b8debfdb81181c42"
