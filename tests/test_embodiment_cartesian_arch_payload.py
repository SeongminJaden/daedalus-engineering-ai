import json
from pathlib import Path

import pytest

from projects.manipulator import embodiment_cartesian_arch_payload as model


def test_arch_payload_archive_has_all_paired_cases():
    path = Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-cartesian-arch-payload-v1.json"
    data = json.loads(path.read_text())
    source = model.base.retime.policy.segments.load(*model.SOURCE)
    expected = {(r["record_id"],n,m) for r in source["references"] for n in ("teacher","clone") for m in (0.,.25,.5)}
    assert len(data["cases"]) == len(expected) == 24
    assert {(r["record_id"],r["policy"],r["payload_kg"]) for r in data["cases"]} == expected
    for r in data["cases"]:
        old = [c for c in source["runs"] if c["record_id"]==r["record_id"] and c["policy"]==r["policy"]]
        assert [c["parent_row_sha256"] for c in r["candidates"]] == [model.family.digest(c) for c in old]
        assert r["retiming"]["status"] == "bounded"
        assert abs(r["retiming"]["boundary_nm"]) == pytest.approx(10)
        assert abs(r["retiming"]["one_percent_shorter_nm"]) > 10
        assert r["segment_s"] == 2*r["retiming"]["minimum_common_segment_s"]
        for c, original in zip(r["candidates"],old,strict=True):
            run = c["run"]
            assert run["max_elbow_residual_nm"] < 1e-8
            assert [s["time_s"] for s in run["sites"]] == pytest.approx([i*r["segment_s"] for i in range(4)])
            if r["payload_kg"] == 0:
                assert run["peaks"] == original["structural"]["peaks"]
                assert run["sites"] == original["run"]["sites"]


def test_new_clock_and_load_implementation_recovers_unloaded_control():
    src = model.base.retime.policy.segments.load(*model.SOURCE)
    route, control = src["references"][0], src["runs"][0]
    ref = model.family.bc._changed_forearm_length(model.family.bc.build_arm(),.02)
    arm = model.arch.wall.section_arm(ref,(50,70,2))
    run = model.simulate(arm,route["policies"]["teacher"],control["segment_s"],0.)
    assert [s["error_m"] for s in run["sites"]] == pytest.approx([s["error_m"] for s in control["run"]["sites"]],abs=1e-12)
    for key, witness in run["peaks"].items():
        assert witness[key] == pytest.approx(control["structural"]["peaks"][key][key],rel=1e-11)
    assert model.retime(ref,dict(rows=[{"passes":False}]),.5)["status"]=="missing_waypoint"


def test_loaded_matched_terms_and_section_identity():
    import numpy as np

    src = model.base.retime.policy.segments.load(*model.SOURCE)
    arm = model.family.bc._changed_forearm_length(model.family.bc.build_arm(),.02)
    section = arm.link("forearm").genome.section
    assert (section.outer_width_m,section.outer_height_m,section.wall_thickness_m)==(.05,.07,.004)
    r = src["references"][0]["policies"]["clone"]["rows"][1]
    q = np.array(r["retained_q_rad"])
    v = np.linspace(-.3,.2,len(q))
    a = np.linspace(.4,-.15,len(q))
    torques = [model.torque(arm,q,v,a,m) for m in model.MASSES]
    assert np.max(abs(torques[-1]-torques[0])) > .1
    np.testing.assert_allclose(torques[1],(torques[0]+torques[-1])/2,atol=1e-12)
    for m,tau in zip(model.MASSES,torques,strict=True):
        np.testing.assert_allclose(model.point.acceleration(arm,q,v,tau,2700.,delta=0.,payload_kg=m),a,atol=1e-11)
