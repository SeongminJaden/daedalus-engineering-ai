import json
import pytest
from core.assembly import forward_kinematics
from projects.manipulator import embodiment_arch_interior_point_wrench as model


def test_archive_reproduces_and_preserves_two_unreachable_rows():
    doc = model.study()
    root = model.ik.route.local.base.fixed.bc.ROOT
    assert (root/"embodiment-arch-interior-point-wrench-v1.json").read_bytes() == (
        json.dumps(doc, indent=2, allow_nan=False)+"\n").encode()
    assert len(doc["cases"]) == 6
    for row in doc["cases"]:
        if row["case"] == "unreachable_control":
            assert row["status"] == "outside_reach_bound" and row["load"] is None and row["zero_control"] is None
        else:
            assert row["zero_control"]["peak_von_mises_pa"] == row["zero_control"]["tcp_displacement_m"] == 0


def test_unit_load_coefficients_against_direct_wrench_solution():
    fixed = model.ik.route.local.base.fixed
    doc = model.study()
    source = fixed.load(*model.SOURCE)
    route = fixed.load(*model.ik.route.SOURCE)
    for row, parent in zip(doc["cases"], source["rows"], strict=True):
        if row["load"] is None:
            continue
        arm = fixed.bc._changed_forearm_length(fixed.bc.build_arm(), row["forearm_change_m"])
        arm.tool_offset_m += route["extension_local_x_m"]
        fk = forward_kinematics(arm,parent["ik"]["retarget_q_rad"])
        ref = model.beam.registered.response(arm,fk,doc["wrench"])
        assert row["load"]["peak_von_mises_pa"] == pytest.approx(ref["peak_von_mises_pa"],rel=1e-10)
        assert row["load"]["tcp_displacement_base_m"] == pytest.approx(ref["tcp_displacement_base_m"],abs=1e-15)
