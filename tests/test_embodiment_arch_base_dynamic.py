import json
import numpy as np
from physics.dynamics.equations import mass_matrix
from projects.manipulator import embodiment_arch_base_dynamic as screen


def saved():
    module = screen.wall.previous
    root = module.family.bc.ROOT
    return module,json.loads((root/"embodiment-arch-base-dynamic-v1.json").read_bytes())


def test_archived_reference_and_identical_controller_clock():
    prev, report = saved()
    archive = prev.family.base.retime.policy.segments.load(*screen.wall.SOURCE)
    base = archive["variants"][report["variant"]]
    original, candidate = report["runs"]
    assert original["commands"] == base["run"]["commands"]
    assert original["sites"] == base["run"]["sites"]
    assert [s["time_s"] for s in candidate["sites"]] == [i*base["segment_s"] for i in range(4)]
    assert [c["time_s"] for c in candidate["commands"]] == [c["time_s"] for c in original["commands"]]
    assert report["calls_sha256"] == prev.family.digest(base["calls"])
    assert report["lineage"]["protocol"] == archive["protocol"]
    assert report["initial_q_rad"] == base["initial_q_rad"]
    assert not original["passes_all"] and original["sites"][1]["passes"] is False


def test_first_command_change_explained_by_base_yaw_inertia():
    prev, report = saved()
    bc = prev.family.bc
    a = bc._changed_forearm_length(bc.build_arm(),.02)
    b = a.model_copy(deep=True)
    b.link("base_column").genome.section.outer_height_m = .1715625
    q = report["initial_q_rad"]
    delta = mass_matrix(b,q,2700.) - mass_matrix(a,q,2700.)
    assert np.count_nonzero(delta) == 1 and delta[0,0] == report["extra_yaw_inertia_kg_m2"]
    source = prev.family.base.retime.policy.segments.load(*prev.lineage.SOURCE)
    group, = [g for g in source["groups"] if g["source_record_id"] == report["lineage"]["source_record_id"]]
    knots = [np.array(s["retained_q_rad"]) for s in group["variants"][report["variant"]]["rows"]]
    a0 = prev.dynamics.structure.slowing.shelf.position.position_acceleration(knots,report["segment_s"],0.,.025,np.zeros(6))
    orig,changed = [np.array(r["commands"][0]["requested_nm"]) for r in report["runs"]]
    np.testing.assert_allclose(changed-orig,delta@a0,atol=1e-12,rtol=1e-12)
