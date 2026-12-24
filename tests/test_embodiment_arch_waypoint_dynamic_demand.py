import json
from pathlib import Path

import numpy as np
import pytest
from projects.manipulator import embodiment_arch_waypoint_dynamic_demand as study

ARCHIVE = Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-arch-waypoint-dynamic-demand-v1.json"


def test_byte_reproduction_and_gravity_parity():
    data = study.study()
    assert (json.dumps(data, sort_keys=True, separators=(",", ":"), allow_nan=False)+"\n").encode() == ARCHIVE.read_bytes()
    previous = study.work.clearance.local.grid.fixed.load(*study.SOURCE)
    for name, case in data["cases"].items():
        baseline = previous["cases"][name]["legs"]
        for i, old in [(0,baseline[0][0]),(-1,baseline[-1][-1])]:
            now = case["samples"][i]
            assert now["q_rad"] == old["q_rad"]
            assert np.allclose(now["torque_nm"], old["holding_nm"], rtol=0, atol=1e-12)
        assert max(r["elbow_projection_error_nm"] for r in case["samples"]) < 1e-8


def test_paired_clock_and_cartesian_route_lineage():
    data = json.loads(ARCHIVE.read_bytes())
    direct, detour = [data["cases"][k]["samples"] for k in ("straight","detour")]
    assert len(direct) == len(detour) == 130
    assert [s["time_s"] for s in direct] == [s["time_s"] for s in detour]
    assert max(abs(np.array(direct[64]["q_rad"])-detour[64]["q_rad"])) == pytest.approx(.25)
    for rows in (direct, detour):
        for i in (0,64,65,129):
            assert all(v == 0 for v in rows[i]["qd_rad_s"]+rows[i]["qdd_rad_s2"])
        assert max(max(map(abs,s["qd_rad_s"])) for s in rows) <= 1.+1e-12
        assert max(max(map(abs,s["qdd_rad_s2"])) for s in rows) <= 8.+1e-12
    assert data["stock_controls"]["straight"]["counts"]["positive_material_overlap"] == 2


def test_threshold_equality_exceedance_and_missing_values():
    peaks = {k:{"value":1.} for k in study.METRICS}
    outcome = study.screen(peaks, {"max_abs_torque_nm":1., "peak_stress_pa":.9})
    assert [outcome[k]["status"] for k in study.METRICS] == ["within","exceeds","unassessed"]
    for bad in (float("nan"), -1.):
        with pytest.raises(ValueError):
            study.screen(peaks, {"peak_stress_pa":bad})
