import hashlib
import json
from core.assembly import forward_kinematics
import pytest
from projects.manipulator import embodiment_sequential_matched_stock as audit


def test_exact_archive_and_pair_roster():
    archive = audit.BUDGET_PATH.with_name("embodiment-sequential-matched-stock-v1.json")
    result = audit.study()
    raw = (json.dumps(result, indent=2, sort_keys=True, allow_nan=False)+"\n").encode()
    assert raw == archive.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == "d440b567e500709c141842cd7fa2c51e456a214012b89c4db90c92836357bd09"
    assert len(result["states"]) == 8 and len(result["occurrences"]) == 12
    for key, state in result["states"].items():
        assert key == audit.digest([state["design_sha256"],state["q_rad"]])
        assert len({tuple(p["pair"]) for p in state["pairs"]}) == 15
        assert sum(p["adjacent"] for p in state["pairs"]) == 5


def test_missing_terminal_and_independent_common_volume():
    result = json.loads(audit.BUDGET_PATH.with_name("embodiment-sequential-matched-stock-v1.json").read_bytes())
    assert {r["placement"] for r in result["occurrences"] if r["state_id"] is None} == {
        "terminal_q_not_archived","blocked"}
    row = next(r for r in result["occurrences"] if r["design"]=="short" and
               r["route"]=="lateral_approach" and r["waypoint"]==0 and r["side"]=="terminal")
    arm = audit.stock._changed_forearm_length(audit.stock.build_arm(),-.02)
    state = result["states"][row["state_id"]]
    fk = forward_kinematics(arm,state["q_rad"])
    cad = audit.stock.geometry.cad
    kernel = cad.require_kernel()
    solids = []
    for name in ("base_column","forearm"):
        link = arm.link(name)
        s = link.genome.section
        blank = cad.build_solid(link.length_m,s.outer_width_m,s.outer_height_m,s.wall_thickness_m,kernel,link_frame=True)
        solids.append(cad._place(blank,fk.link_transforms[name],kernel))
    pair = next(p for p in state["pairs"] if p["pair"]==["base_column","forearm"])
    assert pair["common_volume_mm3"] == pytest.approx((solids[0] & solids[1]).volume, abs=1e-6)
