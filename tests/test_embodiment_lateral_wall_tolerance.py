import math
import pytest
from core.assembly import forward_kinematics
from projects.manipulator import embodiment_lateral_wall_tolerance as study


@pytest.fixture(scope="module")
def report():
    return study.audit()


def test_reported_geometry_and_mass(report):
    for label,c in report["cases"].items():
        nominal=float(label)
        assert [r["wall_mm"] for r in c["rows"]]==[round(nominal-.1,1),nominal,round(nominal+.1,1)]
        assert len({r["properties"]["design_sha256"] for r in c["rows"]})==3
        for r in c["rows"]:
            b=r["properties"]["beam"]
            t=r["wall_mm"]/1000
            assert (b["section"]["outer_width_m"],b["section"]["outer_height_m"])==(.04,.08)
            assert r["metrics"]["mass_kg"]==pytest.approx(2700*b["length_m"]*(.04*.08-(.04-2*t)*(.08-2*t)))
        assert c["continuous_interval_eligibility"] is None


def test_endpoints_use_transferred_states_and_actual_fk(report):
    donor=study.source.radial.bc._changed_forearm_length(study.source.radial.bc.build_arm(),-.02)
    for c in report["cases"].values():
        for r in c["rows"]:
            if r.get("reused_nominal"):
                continue
            assert r["commissioning"] is None and r["static_start"]["pair_count"]==10
            assert r["decisions"][1]["command_m"] is None
            arm=study.source.transfer.wall.section_arm(donor,(40,80,r["wall_mm"]))
            run=r["run"]["run"]
            assert all(run["start"][k]==v for k,v in c["start"].items())
            xyz=forward_kinematics(arm,run["terminal"]["q_rad"]).tool_position()
            assert r["metrics"]["error_m"]==pytest.approx(math.dist(xyz,report["task"]["independent_sites_m"][0]),abs=1e-13)


def test_missing_metric_never_qualifies():
    row=dict(wall_mm=3.4,status=None,metrics=dict(mass_kg=.3))
    assert study.screen([row],study.CAPS)["status"]=="unknown"
    row["status"]="static_start_failed"
    assert study.screen([row],study.CAPS)["status"]=="ineligible"


def test_missing_status_cannot_qualify_even_with_complete_metrics():
    row=dict(wall_mm=3.4,status=None,metrics=dict(mass_kg=.3,error_m=.0005,stress_pa=80000.,torque_nm=3.5))
    assert study.screen([row],study.CAPS)["status"]=="unknown"
    with pytest.raises(ValueError,match="nonempty"):
        study.screen([],study.CAPS)
