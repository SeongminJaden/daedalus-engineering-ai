"""Screen synthetic unloaded holds for shoulder mass calibration and replay a frozen reference."""
from concurrent.futures import ProcessPoolExecutor
import itertools
import json
import math

import numpy as np
from core.assembly import joint_torques
from . import embodiment_behavior_clone_calibration_replay as previous

fb = previous.fb
prior = previous.bias.prior
ARCHIVE = "embodiment-behavior-clone-calibration-replay-v1.json"
ARCHIVE_SHA = "fd3e760da60ea39bd6c7b22d3fb43dd1d15df15813b3a94bf11174de58d0b575"
ANGLES_DEG = tuple(range(-150, 151, 30))


def select(known, plant, start):
    """Keep the original first hold and search one prescribed shoulder/elbow grid."""
    axis = [j.name for j in known.actuated_joints()].index("j2_shoulder")
    def screen(q):
        if not known.within_limits(q, tol=0.):
            return None
        background, sensitivity = prior.hold_model(known, q)
        # Feasibility at selection uses only the pre-calibration nominal model.
        nominal = background + sensitivity * known.link("forearm").mass_kg(prior.DENSITY)
        margin = fb.dynamics.LIMIT_NM - float(max(abs(nominal)))
        if margin < 0:
            return None
        return dict(q_rad=list(q), sensitivity_nm_per_kg=float(sensitivity[axis]),
                    background_nm=float(background[axis]), nominal_static_margin_nm=margin)
    first = screen(start)
    if first is None:
        raise ValueError("Original hold exceeds a nominal design limit")
    eligible = []
    for shoulder, elbow in itertools.product(ANGLES_DEG, repeat=2):
        q = list(start)
        q[1:3] = map(math.radians, (shoulder, elbow))
        row = screen(q)
        if row is not None:
            eligible.append(row)
    if not eligible:
        raise ValueError("No eligible second hold")
    second = max(eligible, key=lambda r: abs(r["sensitivity_nm_per_kg"] - first["sensitivity_nm_per_kg"]))
    holds = [first, second]
    for row in holds:
        tau = joint_torques(plant, row["q_rad"], prior.DENSITY)
        row["plant_static_margin_nm"] = fb.dynamics.LIMIT_NM - float(max(abs(tau)))
        if row["plant_static_margin_nm"] < 0 or not plant.within_limits(row["q_rad"], tol=0.):
            raise ValueError("Selected hold exceeds plant limits")
        row["observation_nm"] = float(tau[axis]) + previous.bias.BIAS_NM
    return dict(fit_measurements=holds, eligible=len(eligible), total=len(ANGLES_DEG)**2,
                shoulder_elbow_grid_deg=ANGLES_DEG, separation_nm_per_kg=abs(
                    first["sensitivity_nm_per_kg"] - second["sensitivity_nm_per_kg"]))


def replay(args):
    design, sign = args
    errors = [sign*previous.EPS, -sign*previous.EPS]
    fit = previous.fit_noise(design, errors)
    _, _, pair, goal, _, plant, _ = previous.matched.inputs()
    link = plant.link("forearm")
    section = link.genome.section
    wall = previous.equivalent_wall_m(fit["mass_kg"], link.length_m, section.outer_width_m,
                                      section.outer_height_m, prior.DENSITY)
    model = previous.matched.wall.section_arm(plant, (section.outer_width_m*1000, section.outer_height_m*1000, wall*1000))
    knots = np.asarray([k["q_rad"] for k in pair["policies"][previous.POLICY]["knots"]])
    return dict(errors_nm=errors, fit=fit, controller_wall_mm=wall*1000, runs=[
        fb.simulate(plant, knots, goal, steps, controller_arm=model, integrator="explicit_midpoint") for steps in (4, 8)])


def study():
    original = fb.dynamics.load(ARCHIVE, ARCHIVE_SHA)
    _, _, pair, _, known, plant, key = previous.matched.inputs()
    knots = pair["policies"][previous.POLICY]["knots"]
    trajectory = fb.bc._digest([pair["design_sha256"], pair["task_id"], previous.POLICY, knots])
    if key != original["plant_sha256"] or trajectory != original["trajectory_sha256"]:
        raise ValueError("Changed plant or reference")
    design = select(known, plant, knots[0]["q_rad"])
    clean = previous.fit_noise(design, [0., 0.])
    if not math.isclose(clean["mass_kg"], original["clean_estimate"]["mass_kg"], rel_tol=0, abs_tol=1e-12):
        raise ValueError("Clean fit does not reproduce matched plant")
    with ProcessPoolExecutor(max_workers=2) as pool:
        cases = dict(zip(("positive_then_negative", "negative_then_positive"),
                         pool.map(replay, [(design, 1), (design, -1)]), strict=True))
    for name, case in cases.items():
        coarse, fine = [r["endpoint_goal_error_m"] for r in case["runs"]]
        case["endpoint_refinement_change_um"] = None if coarse is None or fine is None else 1e6*(fine-coarse)
        case["original_runs"] = original["cases"][name]["runs"]
    return fb.bc.seal(dict(schema="daedalus.bc_pose_design.v1", source_sha256=ARCHIVE_SHA,
        plant_sha256=key, trajectory_sha256=trajectory, task_id=pair["task_id"], split="development",
        clean_fit=clean, clean_runs=original["clean_runs"], original_separation_nm_per_kg=
        2/original["clean_estimate"]["mass_error_gain_kg_per_nm"], design=design, cases=cases,
        scope="Fixed first hold. Second hold maximizes absolute shoulder sensitivity difference over a finite "
              "shoulder/elbow grid with other joints frozen, using nominal static torque and joint travel. "
              "Plant static torque verified after selection. Calibration hold transitions, collision and hardware "
              "unassessed. Two opposing sensor-error corners tested on one unloaded synthetic reference."))


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, sort_keys=True, allow_nan=False))
