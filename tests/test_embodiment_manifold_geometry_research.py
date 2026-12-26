import json
from copy import deepcopy

import numpy as np
import pytest

from projects.manipulator import embodiment_manifold_geometry_research as study


def archived():
    return json.loads(study.ARCHIVE.read_bytes())


def test_wall_rebuild_and_mass():
    d = archived()
    for wall, key in [(4., "control_properties"), (4.1, "properties")]:
        prop = d[key]
        beam = prop["beam"]
        sec = beam["section"]
        assert sec["outer_width_m"] == .04 and sec["outer_height_m"] == .08
        t = wall / 1000
        assert sec["wall_thickness_m"] == t
        mass = (.04 * .08 - (.04 - 2*t) * (.08 - 2*t)) * beam["length_m"] * 2700
        assert beam["mass_kg"] == pytest.approx(mass)
        option = d["development_options"][str(wall)]
        assert option["mass_kg"] == pytest.approx(.96 + mass)
        assert option["design_sha256"] == prop["design_sha256"]
    assert not np.array_equal(d["properties"]["com_inertia_kg_m2"], d["control_properties"]["com_inertia_kg_m2"])


def test_gates_and_state_continuity():
    d = archived()
    state = d["folded_start"]
    for name, ticks, gates in [("movement",64,study.design.prior.MOTION),("hold",16,study.design.prior.HOLD)]:
        phase, state = study.design.prior.phase(d["commissioning_runs"][name], state, ticks, gates)
        assert phase == d["development_options"]["4.1"]["loads"]["200"][name]
    assert state == d["release"]
    paths = [d["development_legs"]]
    if d["evaluation"]["legs"] is not None:
        paths.append(d["evaluation"]["legs"])
    for path in paths:
        state = d["release"]
        for leg in path:
            assert leg["start"] == state
            if state is None:
                assert leg["status"] == "blocked" and leg["run"] is None
            if leg["run"] is not None:
                assert leg["ik"]["within_joint_limits"]
                assert leg["reason"] is None and leg["policy"]["command_m"] is not None
            state = study.control16.terminal(leg,state,16)


def test_selector_rejects_failed_gates_and_missing_coverage():
    d = archived()
    options = d["development_options"]
    assert study.select(options) == d["decision"]
    unknown = deepcopy(options)
    for opt in unknown.values():
        del opt["loads"]["200"]["mark_2"]
    assert study.select(unknown)["body"]["choice"] is None
    rejected = deepcopy(options)
    for opt in rejected.values():
        opt["mass_kg"] = 1.331
    assert study.select(rejected)["body"]["eligible"] == []


def test_transfer_peak_witnesses_and_control_lineage():
    import hashlib
    assert hashlib.sha256(study.ARCHIVE.read_bytes()).hexdigest() == "721142d4624e47c14d0eb7733ba1039d566370463fef64188646ba1fe5d522ed"
    d = archived()
    control = study.source.radial.previous.pinned(study.manifold.ARCHIVE, d["sources"]["manifold"])
    result = d["evaluation"]
    assert result["baseline_4mm"] == control["heldout_scores"]["4.0/16"]
    assert d["decision"]["body"]["choice"] == result["choice"] == "4.1"
    assert d["policy_sha256"] == control["policy_sha256"]
    assert d["release"] != control["outcomes"]["4.0"]["release"]
    assert result["goals_mm"] == control["goals_mm"]
    runs = [*d["commissioning_runs"].values(), *(leg["run"] for leg in result["legs"])]
    peak_stress = max(b["stress_pa"] for run in runs for b in run["beam"])
    peak_torque = max(abs(t) for run in runs for row in run["trace"] if row["command"]
                      for t in row["command"]["requested_nm"])
    assert result["score"]["observed_peaks"] == {"stress_pa": peak_stress, "requested_nm": peak_torque}
    assert peak_stress <= study.CAPS["stress_pa"] < result["baseline_4mm"]["observed_peaks"]["stress_pa"]
    assert all(run["clipped_commands"] == 0 for run in runs)
