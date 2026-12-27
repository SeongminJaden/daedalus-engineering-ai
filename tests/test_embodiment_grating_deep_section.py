import json
import math
import os
from pathlib import Path
import pytest
from projects.manipulator import embodiment_grating_deep_section as study


@pytest.fixture(scope="module")
def report():
    path = os.environ.get("GRATING_DEEP_REPORT")
    return json.loads(Path(path).read_text()) if path else study.audit()


def test_common_redesign_mass_inertia_and_matched_frames(report):
    parent = study.io.pinned(study.POSTURES)
    assert len({c["candidate"]["arm_sha256"] for c in report["cases"]}) == 1
    assert len({c["donor"]["identity"]["arm_sha256"] for c in report["cases"]}) == 2
    for c,old in zip(report["cases"],parent["rows"],strict=True):
        assert c["donor"] == old["start"]
        assert c["poses"]["end"]["tool_m"] == old["attempts"][0]["world_tcp_m"]
        assert c["candidate_props"]["com_inertia_kg_m2"] != c["donor_props"]["com_inertia_kg_m2"]
        dm = c["candidate_props"]["beam"]["mass_kg"]-c["donor_props"]["beam"]["mass_kg"]
        assert math.isclose(c["candidate"]["mass_kg"]-c["donor"]["identity"]["mass_kg"],dm)


def test_no_forecast_after_failed_static_check(report):
    for c in report["cases"]:
        for r in c["poses"].values():
            assert r["passed"] == all(r["checks"].values())
            assert len(r["pairs"]) == 10
            assert r["checks"]["stress_pa"] == (r["hold"]["stress_pa"]<=report["caps"]["stress_pa"])
            assert r["checks"]["torque_nm"] == (r["hold"]["torque_nm"]<=report["caps"]["requested_torque_nm"])
        assert (c["forecast"] is not None) == all(c["gates"].values())
        assert c["actual_execution"] is None
