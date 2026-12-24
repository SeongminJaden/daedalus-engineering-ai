import json
from pathlib import Path

import numpy as np
import pytest
from projects.manipulator import embodiment_arch_waypoint_wall_demand as study

ARCHIVE = Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-arch-waypoint-wall-demand-v1.json"


def test_byte_regeneration_and_clock():
    result = study.study()
    assert (json.dumps(result, sort_keys=True, separators=(",",":"))+"\n").encode() == ARCHIVE.read_bytes()
    source = study.prior.work.clearance.local.grid.fixed.load(*study.PARENT)
    for design in result["designs"]:
        for name, case in design["cases"].items():
            old = source["cases"][name]["samples"]
            for r, parent in zip(case["samples"],old,strict=True):
                assert all(r[k] == parent[k] for k in ("q_rad","qd_rad_s","qdd_rad_s2","time_s","leg","index"))
            if design["wall_mm"] == 4:
                assert case["samples"] == old


def test_section_mass_and_rigid_beam_balance():
    result = json.loads(ARCHIVE.read_bytes())
    assert len({d["design_sha256"] for d in result["designs"]}) == 3
    for d in result["designs"]:
        t = d["wall_mm"]/1000
        props = d["section"]
        area = .05*.07-(.05-2*t)*(.07-2*t)
        assert props["mass_kg"] == pytest.approx(area*props["length_m"]*result["density_kg_m3"])
        for case in d["cases"].values():
            assert max(row["elbow_projection_error_nm"] for row in case["samples"]) < 1e-8
            assert case["peaks"]["max_abs_torque_nm"] == np.max(np.abs([r["torque_nm"] for r in case["samples"]]))


def test_nested_stock_geometry_at_route_witnesses():
    result = json.loads(ARCHIVE.read_bytes())
    controls = result["designs"][-1]["cad_witnesses"]
    for d in result["designs"]:
        for now, old in zip(d["cad_witnesses"], controls, strict=True):
            assert now["q_sha256"] == old["q_sha256"]
            for p,b in zip(now["pairs"],old["pairs"],strict=True):
                assert p["pair"] == b["pair"]
                assert p["distance_mm"] >= b["distance_mm"]-1e-7
                assert p["common_volume_mm3"] <= b["common_volume_mm3"]+1e-6
            pair, = [p for p in now["pairs"] if p["pair"] == ["base_column","forearm"]]
            if now["route"] == "detour":
                assert pair["distance_mm"] == 0.31546486
            else:
                assert pair["status"] == "positive_material_overlap"
