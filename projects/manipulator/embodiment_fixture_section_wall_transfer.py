"""Transfer two station 01 resized support ratings to a matched development station 02 case."""
from concurrent.futures import ProcessPoolExecutor
from fractions import Fraction
import json

from .embodiment_fixture_section_wall_resize import ref, rounded
from .embodiment_fixture_section_ramp_wall import measure
from .embodiment_fixture_section_design_selector import rigid

SOURCE = "e072b8d7c9818ed860a09104cad924770297a3bd26563a2c66f7d2ce7526b14f"
TASK = "panel_rows-02"
TASK_SHA = "feab321fe78d8550c5c1e8056ea735a39145305818d6b3a88035d0c948d43179"
FLOOR = 36500.


def frozen_ratings():
    source = ref.frozen("embodiment-fixture-section-wall-resize-v1.json", SOURCE)
    cell, = (r for r in source["decisions"] if
             (r["mass_cap_kg"], r["nominal_cap_nm_rad"], r["required_margin_nm_rad"]) == (.81, 2030000, FLOOR))
    rows = [r for r in cell["candidates"] if r["actual_wall_mm"] == 6.10]
    if len(rows) != 2 or {r["updates"] for r in rows} != {3, 4} or not all(r["eligible"] for r in rows):
        raise ValueError("Missing verified station 01 designs")
    return [(r["updates"], r["required_nominal_nm_rad"]) for r in rows]


def replay(design):
    updates, nominal = design
    effective = float(Fraction(nominal)*9/10)
    case = measure(6.10, matched_controller=True, velocity_phase=0., support=effective,
                   task_id=TASK, adoption_updates=updates)
    return summarize(case, updates, nominal)


def summarize(case, updates, nominal):
    out = case["outcome"]
    if out["task_sha256"] != TASK_SHA or tuple(case["plant_section_mm"]) != (80,100,6.10) or out["updates_to_adopt"] != updates:
        raise ValueError("Unexpected transfer task or geometry")
    run, struct = out["run"], out["structure"]
    complete = run["status"] == "completed" and out["sample_count"] == 768
    retained = Fraction(nominal)*9/10
    interval = margin = upper_pass = support_pass = reserve_pass = None
    if complete and struct is not None:
        support_pass = reserve_pass = False
        if struct["finite_solution"]:
            lo, hi = struct["minimum_nm_rad"], struct["maximum_nm_rad"]
            interval = [lo, hi]
            margin = rounded(retained-Fraction(lo), False)
            upper_pass = hi is None or nominal <= hi
            support_pass = upper_pass and retained >= lo
            reserve_pass = upper_pass and retained >= Fraction(lo) + Fraction(FLOOR)
    metrics = rigid(run)
    rigid_pass = complete and metrics["dwell_pass"] and metrics["clip_count"] == 0
    return dict(updates=updates, nominal_nm_rad=nominal, evaluated_peak_support_nm_rad=float(retained),
                run=run, rigid_metrics=metrics, sample_count=out["sample_count"], complete=complete,
                prefit_prefix_count=out["prefix_count"], prefit_prefix_sha256=out["prefix_sha256"],
                stiffness_interval_nm_rad=interval, nominal_upper_pass=upper_pass, support_pass=support_pass,
                effective_margin_nm_rad=margin, reserve_pass=reserve_pass, peaks=case["peaks"],
                joint_pass=bool(rigid_pass and reserve_pass))


def study():
    designs = frozen_ratings()
    with ProcessPoolExecutor(max_workers=2) as pool:
        rows = list(pool.map(replay, designs))
    a, b = rows
    comparable = a["prefit_prefix_count"] == b["prefit_prefix_count"] == 98
    if comparable and (a["prefit_prefix_sha256"] != b["prefit_prefix_sha256"] or a["run"]["fit"] != b["run"]["fit"]):
        raise ValueError("Pre-adoption trajectory or fit differs")
    return dict(schema="daedalus.fixture_section_wall_transfer.v1", split="development", task_id=TASK,
                task_sha256=TASK_SHA, station01_resize_sha256=SOURCE, actual_mm=6.10, indicated_mm=6.10,
                velocity_phase=0., required_margin_nm_rad=FLOOR, loss_fraction=.1, budget_m=1e-6,
                common_prefit_history_and_fit_verified=comparable, cases=rows,
                scope="One matched reading and encoder origin. Rigid simulated motion and sampled one-way structural "
                      "response. Null upper endpoint inside a finite solution means unbounded above. "
                      "Ratings are frozen before transfer. Other station 02 conditions remain unassessed.")


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, sort_keys=True, allow_nan=False))
