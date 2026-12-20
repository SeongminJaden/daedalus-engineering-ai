"""Separate beam and rotational support deflection on two frozen development histories."""
from concurrent.futures import ProcessPoolExecutor
from fractions import Fraction
import json
import math
import numpy as np

from .embodiment_fixture_section_ramp import ref, run_case
from .embodiment_fixture_moment_budget import MAX, bounds, value

SOURCES = {
    "embodiment-wall-profile-schedule-midpoint-v1.json": "e1a99c50ddef9a3f5c68c69da8b47b2fbc2aa592c55b47ba76b1d4926b36ae7c",
    "embodiment-wall-profile-station-midpoint-v1.json": "bb8db5abcd31e64fdb3d1d4e6c0010f83229833d000ea382ecbca15e706b0b2c",
}


def response(samples, stiffness, limit):
    if not samples or not math.isfinite(stiffness) or stiffness <= 0 or not math.isfinite(limit) or limit <= 0:
        raise ValueError("Positive finite stiffness, limit and nonempty history required")
    peaks = {}
    lower, upper = 1, MAX
    lower_tick = upper_tick = None
    impossible = []
    for tick, beam, coefficient in samples:
        support = coefficient / stiffness
        finite = beam + support
        for name, vector in (("rigid_support", beam), ("support_only", support), ("finite_support", finite)):
            norm = float(np.linalg.norm(vector))
            if name not in peaks or norm > peaks[name]["displacement_m"]:
                peaks[name] = dict(tick=tick, time_s=tick/192, displacement_m=norm,
                                   beam_local_m=beam.tolist(), support_local_m=support.tolist(),
                                   total_local_m=finite.tolist())
        interval = bounds(beam, coefficient, limit)
        if interval is None:
            impossible.append(tick)
        else:
            if interval[0] > lower:
                lower, lower_tick = interval[0], tick
            if interval[1] < upper:
                upper, upper_tick = interval[1], tick
    feasible = not impossible and lower <= upper
    minimum = value(lower) if feasible else None
    def passes(k):
        return all(sum((Fraction(a) + Fraction(b)/Fraction(k))**2 for a,b in zip(beam,coef,strict=True))
                   <= Fraction(limit)**2 for _,beam,coef in samples)
    replay = None
    if feasible:
        weaker = math.nextafter(minimum, 0.)
        replay = dict(minimum_pass=passes(minimum), preceding_float_nm_rad=weaker,
                      preceding_float_pass=passes(weaker) if weaker > 0 else None)
        if not replay["minimum_pass"] or replay["preceding_float_pass"]:
            raise ValueError("Minimum stiffness boundary failed replay")
    return dict(peaks=peaks, sample_count=len(samples), impossible_ticks=impossible,
                status="feasible" if feasible else ("no_finite_support_at_sample" if impossible else "disjoint_intervals"),
                minimum_effective_nm_rad=minimum, maximum_effective_nm_rad=value(upper) if feasible and upper<MAX else None,
                lower_binding_tick=lower_tick, upper_binding_tick=upper_tick, boundary_replay=replay)


def case(filename, *, source_sha=None, phase=0., assignment="matched"):
    source = ref.frozen(filename, source_sha or SOURCES[filename])
    cell, = (r for r in source["cases"] if r["assignment"]==assignment and r["velocity_phase"]==phase)
    expected = cell["trial"]
    controller_wall = cell["predictor_and_estimator_wall_mm"]
    if assignment not in ("matched","torque_only") or cell["torque_wall_mm"] != source["physical_wall_mm"]:
        raise ValueError("Unsupported model assignment")
    if source["split"] != "development" or source["task_id"] not in ("panel_rows-01", "panel_rows-02"):
        raise ValueError("Expected frozen development task")
    limits = source.get("limits",source)
    k = limits["nominal_nm_rad"] * (1-limits["loss_fraction"])
    dims = (80,100,source["physical_wall_mm"])
    samples = []
    def capture(state,link,moment,beam,coef):
        if state["tick"] != len(samples):
            raise ValueError("Noncontiguous trace")
        samples.append((state["tick"],beam.copy(),coef.copy()))
    run = run_case(len(source["fractions"]), task_id=source["task_id"], dims=dims, controller_dims=(*dims[:2],controller_wall),
                   torque_matches_physical=assignment=="torque_only",
                   velocity_phase=phase, adoption_fractions=source["fractions"], observe=capture)
    if (run["run"]!=expected["run"] or run["task_sha256"]!=source["task_sha256"] or
        run["prefix_sha256"]!=expected["prefix_sha256"] or run["sample_count"]!=len(samples) or len(samples)!=768):
        raise ValueError("Frozen trajectory replay differs")
    measured = response(samples, k, limits["displacement_limit_m"])
    peak = measured["peaks"]["finite_support"]
    old = expected["common_support_peaks"]["displacement_m"]
    expected_minimum = expected["support"]["lower_nm_rad"] if expected["support"] else None
    if (peak["displacement_m"]!=old["displacement_m"] or peak["tick"]!=old["tick"] or
        peak["total_local_m"]!=old["tool_vector_local_m"] or measured["minimum_effective_nm_rad"]!=expected_minimum):
        raise ValueError("Frozen finite-support peak or stiffness lower bound differs")
    return dict(task_id=source["task_id"], task_sha256=source["task_sha256"], source=filename,
                effective_baseline_nm_rad=k, budget_m=limits["displacement_limit_m"],
                verified_baseline=True, **measured)


def study():
    with ProcessPoolExecutor(max_workers=2) as pool:
        rows=list(pool.map(case,SOURCES))
    lower=max((r["minimum_effective_nm_rad"] for r in rows if r["status"]=="feasible"),default=None)
    upper=min((r["maximum_effective_nm_rad"] for r in rows if r["maximum_effective_nm_rad"] is not None),default=None)
    feasible=all(r["status"]=="feasible" for r in rows) and (upper is None or lower<=upper)
    return dict(schema="daedalus.development_compliance.v1",split="development",wall_mm=5.96,assignment="matched",
                velocity_phase=0., source_sha256=SOURCES,cases=rows,common_effective_interval_nm_rad=[lower,upper] if feasible else None,
                scope="Two nominal-wall matched zero-phase rigid trajectories. One-way equivalent-static bending, shear "
                "and root rotation at 192 Hz. Stiffness interval addresses the displacement limit only.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
