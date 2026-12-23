import json
from collections import Counter

import numpy as np
from core.assembly import forward_kinematics
from projects.manipulator import embodiment_arch_interior_wrench as screen


def archive():
    fixed = screen.path.prior.height.baseline.local.base.fixed
    return fixed, (fixed.bc.ROOT/"embodiment-arch-interior-wrench-v1.json").read_bytes()


def test_exact_archive_lineage_and_zero_controls():
    fixed, raw = archive()
    report = screen.study()
    assert (json.dumps(report,indent=2,allow_nan=False)+"\n").encode() == raw
    assert Counter(r["kind"] for r in report["poses"].values()) == {"recorded":84,"interior":246}
    assert len(report["routes"]) == 8
    assert set(report["poses"]) == {k for row in report["routes"] for k in row["ordered_pose_ids"]}
    for p in report["poses"].values():
        assert p["walls"]["4"]["design_sha256"] == p["source_design_sha256"]
        for v in p["walls"].values():
            assert all(v["zero"][k] == 0 for k in screen.METRICS)


def test_direct_registered_model_at_paired_interior_stress_witnesses():
    fixed, raw = archive()
    report = json.loads(raw)
    source = fixed.load(*screen.INTERIOR)
    motion = fixed.load(*screen.path.prior.height.baseline.SOURCE)
    for design in {r["design_sha256"] for r in report["routes"]}:
        route = next(r for r in report["routes"] if r["design_sha256"] == design)
        original = next(r for r in motion["rows"] if r["pair_id"] == route["pair_id"])
        arm = fixed.bc._changed_forearm_length(fixed.bc.build_arm(),original["forearm_change_m"])
        arm.tool_offset_m += motion["extension_local_x_m"]
        arm.link("base_column").genome.section.outer_height_m = source["candidate_height_mm"]/1000
        for gauge in (2,4):
            variant = screen.registered.prior.wall.section_arm(arm,(50,70,gauge))
            key = max((k for k,r in report["poses"].items() if r["kind"] == "interior" and r["source_design_sha256"] == design),
                      key=lambda k:report["poses"][k]["walls"][str(gauge)]["load"]["peak_von_mises_pa"])
            expected = screen.registered.response(variant,forward_kinematics(variant,source["interiors"][key]["q_rad"]),
                                                   report["wrench"])
            found = report["poses"][key]["walls"][str(gauge)]["load"]
            np.testing.assert_allclose(found["tcp_displacement_base_m"],expected["tcp_displacement_base_m"],rtol=1e-12,atol=1e-18)
            np.testing.assert_allclose(found["peak_von_mises_pa"],expected["peak_von_mises_pa"],rtol=1e-12)
