"""Isolate station 02 wall under-reading by encoder-origin interaction at frozen ratings."""
from concurrent.futures import ProcessPoolExecutor
from fractions import Fraction
import json

from .embodiment_fixture_section_wall_phase import ZERO_SHA, paired, transfer
from .embodiment_fixture_section_wall_reading import READING, compare
from .embodiment_fixture_section_wall_symmetry import LOW_SHA

PHASE_SHA = "81bea43792d63f6b04582b21d3655ffa2aeee55d714253a5b5da07b9aedefffe"


def replay(design):
    updates, nominal = design
    case = transfer.measure(6.10, controller_wall_mm=READING, velocity_phase=.5,
                            support=float(Fraction(nominal)*9/10), task_id=transfer.TASK,
                            adoption_updates=updates)
    return transfer.summarize(case, updates, nominal)


def interaction(matched_zero, matched_half, low_zero, low_half):
    matched = paired(matched_zero, matched_half)
    low = paired(low_zero, low_half)
    zero_reading = compare(matched_zero, low_zero)
    half_reading = compare(matched_half, low_half)
    effects = {}
    if matched["half_minus_zero"] is not None and low["half_minus_zero"] is not None:
        for key, m in matched["half_minus_zero"].items():
            l = low["half_minus_zero"][key]
            effects[key] = dict(matched_half_minus_zero=m, low_half_minus_zero=l,
                                zero_low_minus_matched=zero_reading["low_minus_matched"][key],
                                half_low_minus_matched=half_reading["low_minus_matched"][key],
                                interaction=l-m if l is not None and m is not None else None)
    return dict(updates=low_half["updates"], effects=effects, matched_phase_control=matched,
                low_phase_control=low, all_four_joint_pass=all(
                    r["joint_pass"] for r in (matched_zero,matched_half,low_zero,low_half)))


def study():
    names = [("transfer",ZERO_SHA,6.10,0.),("phase",PHASE_SHA,6.10,.5),("reading",LOW_SHA,READING,0.)]
    controls = []
    designs = transfer.frozen_ratings()
    for name, sha, reading, phase in names:
        d = transfer.ref.frozen(f"embodiment-fixture-section-wall-{name}-v1.json",sha)
        if (d["task_sha256"],d["station01_resize_sha256"],d["actual_mm"],d["indicated_mm"],d["velocity_phase"]) != (
                transfer.TASK_SHA,transfer.SOURCE,6.10,reading,phase) or [
                (r["updates"],r["nominal_nm_rad"]) for r in d["cases"]] != designs:
            raise ValueError("Mismatched source station, reading, phase or frozen ratings")
        controls.append(d["cases"])
    with ProcessPoolExecutor(max_workers=2) as pool:
        rows=list(pool.map(replay,designs))
    a,b=rows
    prefix=a["prefit_prefix_count"]==b["prefit_prefix_count"]==98
    if prefix and (a["prefit_prefix_sha256"]!=b["prefit_prefix_sha256"] or a["run"]["fit"]!=b["run"]["fit"]):
        raise ValueError("Low half-phase pre-adoption states or fit differ")
    return dict(schema="daedalus.fixture_section_wall_interaction.v1", split="development",task_id=transfer.TASK,
                task_sha256=transfer.TASK_SHA, station01_resize_sha256=transfer.SOURCE,
                control_sha256={name:sha for name,sha,_,_ in names},
                actual_mm=6.10,indicated_mm=READING,velocity_phase=.5,required_margin_nm_rad=transfer.FLOOR,
                loss_fraction=.1,budget_m=1e-6,common_prefit_history_and_fit_verified=prefix,cases=rows,
                comparisons=[interaction(*group) for group in zip(*controls,rows,strict=True)],
                scope="Interaction equals the half-minus-zero phase effect at 6.08 mm minus the same effect "
                      "at 6.10 mm. Discrete simulation at station 02 and one-way structural response.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
