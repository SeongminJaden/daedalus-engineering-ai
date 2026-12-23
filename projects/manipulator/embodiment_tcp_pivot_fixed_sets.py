"""Isolate three flange readout effects with two frozen fit sets, using paired slot draws."""
import json
from statistics import mean
import numpy as np
from . import embodiment_tcp_pivot_pose_design as design

SOURCE = ("embodiment-tcp-pivot-pose-design-v1.json","74ce0e3ad8dd19582b5b6ab1e32be62006252324b2e3ad2ef45de1a20f661f01")
SETS = {"baseline":[0,1,2],"selected":[1,2,5]}
METRICS = ("fit_rms_m","verification_observed_m","verification_clean_m","tcp_offset_error_m")


def compare_scenario(frames, held, truth, settings, seeds):
    trials = []
    for seed in seeds:
        pair = {}
        for name, ids in SETS.items():
            observed = design.readout.perturb([*(frames[i] for i in ids),held],seed,*settings)
            pair[name] = design.readout.evaluate(observed[:3],observed[3],held,*truth)
        if pair["baseline"]["verification_pose_sha256"] != pair["selected"]["verification_pose_sha256"]:
            raise ValueError("The paired held-out observations differ")
        trials.append(dict(seed=seed, **pair))
    complete = [r for r in trials if all(r[name]["scores"] is not None for name in SETS)]
    summary = {}
    for metric in METRICS:
        diffs = [r["selected"]["scores"][metric]-r["baseline"]["scores"][metric] for r in complete]
        summary[metric] = None if not complete else dict(
            baseline_mean=mean(r["baseline"]["scores"][metric] for r in complete),
            selected_mean=mean(r["selected"]["scores"][metric] for r in complete),
            mean_paired_delta=mean(diffs), selected_lower_count=sum(d<0 for d in diffs))
    return dict(trials=trials,complete_pair_count=len(complete),summary=summary)


def study():
    readout = design.readout
    prior = design.pivot.pose_solver.route.design.prior
    digest = prior.clone.bc._digest
    src = prior.load(*SOURCE)
    calibration = prior.load(*readout.SOURCE)
    controls = prior.load(*design.READOUT)
    held_record = calibration["records"][-1]
    frames = [r["base_from_flange"] for r in src["fit_candidates"]]
    if (src["sources"][readout.SOURCE[0]] != readout.SOURCE[1] or src["sources"][design.READOUT[0]] != design.READOUT[1]
            or digest(src["fit_candidates"]) != src["fit_pool_sha256"] or digest(held_record) != src["verification_pose_sha256"]
            or held_record["role"] != "verification" or not held_record["accepted"]
            or src["result"]["selection"]["selected_ids"] != SETS["selected"]
            or any(src["result"]["evaluations"][k]["ids"] != ids or any(frames[i] is None for i in ids)
                   for k,ids in SETS.items())):
        raise ValueError("Changed frozen fit sets, source hashes or verification split")
    truth = calibration["synthetic_tip_offset_m"],calibration["synthetic_pivot_base_m"]
    held = np.asarray(held_record["base_from_flange"])
    cases = {}
    for control in controls["cases"]:
        name = control["name"]
        settings = readout.SCENARIOS[name]
        seeds = readout.SEEDS if settings[0] or settings[1] else (0,)
        case = compare_scenario(frames,held,truth,settings,seeds)
        for row,expected in zip(case["trials"],control["trials"],strict=True):
            if dict(seed=row["seed"],**row["baseline"]) != expected:
                raise ValueError("Prior baseline readout does not reproduce")
            if name == "combined" and dict(seed=row["seed"],**row["selected"]) != src["result"]["evaluations"]["selected"]["trials"][row["seed"]]:
                raise ValueError("Prior selected combined-noise readout does not reproduce")
        cases[name] = dict(translation_noise_half_width_m=settings[0],rotation_component_half_width_rad=settings[1],
                           translation_grid_m=settings[2],**case)
    return dict(schema="daedalus.tcp_pivot_fixed_sets.v1",sources=dict([SOURCE,readout.SOURCE,design.READOUT]),
                fit_pool_sha256=src["fit_pool_sha256"],verification_record_sha256=src["verification_pose_sha256"],
                extended_design_sha256=src["extended_design_sha256"],sets=SETS,cases=cases,
                scope="Same synthetic arm, frozen fit triples and one previously used verification orientation. "
                      "For each seed, base-frame translation shifts and right-composed flange-local rotation vectors "
                      "are paired by slot (fit slots 0/1/2, verification slot 3), not by candidate ID. The shared "
                      "orientations in different slots receive different draws. Quantization rounds each absolute "
                      "base-frame translation component on a fixed 100 µm grid, nearest-even; grid-only and clean "
                      "are deterministic single pairs. Perturbed and clean verification use the same fitted parameters. "
                      "Finite comparisons do not establish causal shares of combined error, hardware accuracy or bounds.")


if __name__ == "__main__":
    print(json.dumps(study(),indent=2,allow_nan=False))
