from fractions import Fraction
import json
import math
from projects.manipulator import embodiment_intermediate_wall as s
from projects.manipulator.embodiment_design_benchmark import ref


def test_common_support_and_minimum_boundary():
    result=s.screen(1750000.123,None)
    nominal=result["minimum_verified_nominal_nm_rad"]
    assert Fraction(math.nextafter(nominal,-math.inf))*9/10<Fraction(1750000.123)+s.FLOOR<=Fraction(nominal)*9/10
    assert s.screen(1750000.,s.NOMINAL-1,True)["status_at_common_rating"]=="unassessed_above_witness"
    assert s.screen(1750000.,s.NOMINAL-1)["status_at_common_rating"]=="exceeds_upper"
    assert s.screen(s.NOMINAL,None)["status_at_common_rating"]=="insufficient_lower_margin"


def test_archive_paired_conditions_and_mass():
    d=json.loads((ref.ROOT/"embodiment-intermediate-wall-v1.json").read_bytes())
    bench=s.benchmark()
    assert {r["actual_wall_mm"] for r in bench["designs"]}=={5.9,6.1}
    assert d["benchmark_control_sha256"]==s.BENCHMARK_SHA and len(d["cases"])==2
    assert d["common_prefix_and_fit_verified"]
    a,b=d["cases"]
    assert a["prefix_sha256"]==b["prefix_sha256"] and a["run"]["fit"]==b["run"]["fit"]
    assert a["forearm_mass_kg"]==b["forearm_mass_kg"]
    masses=[c["forearm_mass_kg"] for c in bench["designs"]]
    assert min(masses)<a["forearm_mass_kg"]<max(masses)
    assert len(d["matched_controls"])==4
    for pair in d["matched_controls"]:
        row,=(c for c in bench["records"] if c["record_id"]==pair["control_record_id"])
        assert row["condition_id"]==d["condition_id"] and row["indicated_wall_error_um"]==row["velocity_phase"]==0
        assert row["transfer_rms_m"]==pair["control_transfer_rms_m"]
    for r in d["cases"]:
        assert r["sample_count"]==768 and r["run"]["width_height_wall_mm"]==[80,100,6.]
        sample_pass=r["common_support_peaks"]["displacement_m"]["displacement_m"]<=d["displacement_limit_m"]
        hi=r["support"]["upper_or_witness_nm_rad"]
        expected=sample_pass and (hi is None or s.NOMINAL<=hi) and r["support"]["effective_margin_nm_rad"]>=s.FLOOR
        assert r["joint_pass"]==(expected and r["rigid"]["dwell_pass"] and r["rigid"]["clip_count"]==0)
