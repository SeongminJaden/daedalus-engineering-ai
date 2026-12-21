import itertools
import json
import numpy as np
from projects.manipulator import embodiment_behavior_clone_wall_tare as m


def test_archive_and_adverse_sensor_readings():
    data = json.loads((m.fb.bc.ROOT/"embodiment-behavior-clone-wall-tare-v1.json").read_text())
    m.fb.bc.verify(data)
    frozen = m.fb.dynamics.load(m.access.SOURCE,data["calibration_sha256"])
    s = np.array([h["sensitivity_nm_per_kg"] for h in frozen["holds"]])
    assert len(data["calibration_cases"]) == 4
    for r in data["calibration_cases"]:
        matched = r["physical_wall_mm"] == r["tare_wall_mm"]
        for signs in itertools.product([-1,1],repeat=4):
            error = data["per_reading_error_nm"]
            sensor = np.array(r["sensor_nm"])+error*np.reshape(signs,(2,2))
            fit = m.compare(np.array(r["tare_nm"]),sensor,s,error)["fit"]
            assert (fit["status"]=="identified")==matched
            if matched:
                lo,hi=fit["feasible_mass_interval_kg"]
                assert lo <= .25 <= hi
        if not matched:
            assert r["minimum_interval_gap_under_sensor_errors_kg"] > 0
        if matched and r["physical_wall_mm"]==3:
            assert r["fit"]==frozen["fit"]


def test_static_comparison_includes_four_knots_each_trace():
    data = json.loads((m.fb.bc.ROOT/"embodiment-behavior-clone-wall-tare-v1.json").read_text())
    thin,thick=[data["sections"][k] for k in ("2","3")]
    assert data["static_samples_per_wall"] == 8
    assert thin["forearm_mass_kg"]<thick["forearm_mass_kg"]
    for metric in ("peak_root_normal_stress_pa","tcp_displacement_norm_m"):
        assert thin["static_extrema"][metric]["value"]>thick["static_extrema"][metric]["value"]
