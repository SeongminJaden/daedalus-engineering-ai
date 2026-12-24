import json
from pathlib import Path

import numpy as np
from core.assembly import gravity_vector, position_jacobian
from projects.manipulator import embodiment_arch_waypoint_payload_demand as study

ARCHIVE = Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-arch-waypoint-payload-demand-v1.json"


def test_reproducible_roster_and_projection():
    data = study.study()
    assert (json.dumps(data,sort_keys=True,separators=(",",":"))+"\n").encode() == ARCHIVE.read_bytes()
    assert {(c["wall_mm"],c["route"],c["payload_kg"]) for c in data["results"]} == {
        (w,r,m) for w in (2,3,4) for r in ("straight","detour") for m in study.MASSES}
    assert len(data["results"]) == 18
    assert max(row["elbow_projection_error_nm"] for c in data["results"] for row in c["samples"]) < 1e-8


def test_trace_identity_and_zero_control():
    grid = study.wall.prior.work.clearance.local.grid
    parent = grid.fixed.load(*study.SOURCE)
    data = json.loads(ARCHIVE.read_bytes())
    for c in data["results"]:
        arm, = [d for d in parent["designs"] if d["design_sha256"] == c["design_sha256"]]
        original = arm["cases"][c["route"]]
        assert grid.fixed.bc._digest(original["samples"]) == c["source_trace_sha256"]
        assert len(c["samples"]) == 130
        for r,orig in zip(c["samples"],original["samples"],strict=True):
            assert (r["leg"],r["index"],r["time_s"]) == (orig["leg"],orig["index"],orig["time_s"])
            if c["payload_kg"] == 0.:
                assert all(r[k] == orig[k] for k in r)


def test_independent_virtual_work_at_rest_and_signed_midload():
    grid = study.wall.prior.work.clearance.local.grid
    fixed = grid.fixed
    route = fixed.load(*study.wall.prior.work.SOURCE)
    stock = fixed.bc._changed_forearm_length(fixed.bc.build_arm(),route["forearm_change_m"])
    stock.tool_offset_m += fixed.load(*grid.base.stock.SOURCE)["extension_local_x_m"]
    stock.link("base_column").genome.section.outer_height_m = route["height_mm"]/1000
    data = json.loads(ARCHIVE.read_bytes())
    archives = [r for r in data["results"] if r["wall_mm"] == 4 and r["route"] == "detour"]
    assert [r["payload_kg"] for r in archives] == list(study.MASSES)
    unloaded, mid, loaded = [np.array([s["torque_nm"] for s in r["samples"]]) for r in archives]
    np.testing.assert_allclose(mid, (loaded+unloaded)/2, rtol=0, atol=1e-12)
    for i,q in zip((0,64,129),route["q_vertices"],strict=True):
        np.testing.assert_allclose((loaded-unloaded)[i], -position_jacobian(stock,q).T@(.25*gravity_vector()),
                                   rtol=0, atol=1e-12)
