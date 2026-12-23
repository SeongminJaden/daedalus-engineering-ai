"""Deterministic synthetic flange readout perturbations on a pinned four-pose TCP pivot."""
import json
import numpy as np
from scipy.spatial.transform import Rotation
from . import embodiment_tcp_pivot as pivot

SOURCE = ("embodiment-tcp-pivot-v1.json","92d938f6fe9eac7b123a87366f4a6f6cc04f9665655c479b4ea2c6df5fd127da")
SEEDS = tuple(range(8))
# Named cases: translation noise half-width (m), local rotation-vector noise
# half-width per component (rad), Cartesian translation quantizer step (m).
SCENARIOS = {
    "clean": (0., 0., 0.),
    "translation_noise": (50e-6, 0., 0.),
    "rotation_noise": (0., np.deg2rad(.05), 0.),
    "translation_grid": (0., 0., 100e-6),
    "combined": (50e-6, np.deg2rad(.05), 100e-6),
}


def perturb(frames, seed, translation_m, angle_rad, step_m):
    observed = np.array(frames,dtype=float,copy=True)
    rng = np.random.Generator(np.random.PCG64(seed))
    shifts = rng.uniform(-1,1,(len(observed),3))
    turns = rng.uniform(-1,1,(len(observed),3))
    observed[:,:3,3] += shifts * translation_m
    if angle_rad:
        observed[:,:3,:3] = observed[:,:3,:3] @ Rotation.from_rotvec(turns*angle_rad).as_matrix()
    if step_m:
        observed[:,:3,3] = np.rint(observed[:,:3,3]/step_m)*step_m
    return observed


def evaluate(fit_frames, verification_frame, clean_verification_frame, true_tip, true_pivot):
    digest = pivot.pose_solver.route.design.prior.clone.bc._digest
    observation = pivot.input_record(fit_frames.tolist())
    solution = pivot.fit(observation)
    scores = None
    if solution["status"] == "fitted":
        tcp = np.asarray(solution["tcp_flange_m"])
        center = np.asarray(solution["pivot_base_m"])
        def residual(t):
            return float(np.linalg.norm(t[:3,:3]@tcp+t[:3,3]-center))
        scores = dict(fit_rms_m=float(np.sqrt(np.mean(np.square(solution["residual_norms_m"])))),
                      verification_observed_m=residual(verification_frame),verification_clean_m=residual(clean_verification_frame),
                      tcp_offset_error_m=float(np.linalg.norm(tcp-true_tip)),pivot_position_error_m=float(np.linalg.norm(center-true_pivot)))
    output = dict(fit=solution,scores=scores)
    return dict(fit_observations_sha256=digest(observation), verification_pose_sha256=digest(verification_frame.tolist()),
                output_sha256=digest(output), **output)


def study():
    prior = pivot.pose_solver.route.design.prior
    digest = prior.clone.bc._digest
    source = prior.load(*SOURCE)
    records = source["records"]
    if [r["role"] for r in records] != ["fit","fit","fit","verification"] or not all(r["accepted"] for r in records):
        raise ValueError("Required source observations unavailable or split changed")
    frames = np.asarray([r["base_from_flange"] for r in records])
    if digest(pivot.input_record(frames[:3].tolist())) != source["observations_sha256"]:
        raise ValueError("Frozen fitting observations differ")
    cases = []
    for name, settings in SCENARIOS.items():
        observations = []
        seeds = SEEDS if settings[0] or settings[1] else (0,)
        for seed in seeds:
            observed = perturb(frames,seed,*settings)
            output = evaluate(observed[:3],observed[3],frames[3],source["synthetic_tip_offset_m"],source["synthetic_pivot_base_m"])
            if name == "clean" and output["fit"] != source["fit"]:
                raise ValueError("Clean fit does not reproduce source")
            observations.append(dict(seed=seed, **output))
        success = [o["scores"] for o in observations if o["scores"] is not None]
        extrema = {k:dict(min=min(s[k] for s in success),max=max(s[k] for s in success)) for k in success[0]} if success else None
        cases.append(dict(name=name,translation_noise_half_width_m=settings[0],rotation_noise_component_half_width_rad=settings[1],
                          translation_grid_m=settings[2],trials=observations,observed_ranges_m=extrema))
    return dict(schema="daedalus.tcp_pivot_readout.v1",sources=dict([SOURCE]),source_fit_sha256=source["observations_sha256"],
                clean_verification_pose_sha256=digest(frames[3].tolist()),design_sha256=source["extended_design_sha256"],
                cases=cases,scope="Base-frame translation noise and flange-local right-composed rotation-vector noise use "
                "independent uniform components and paired PCG64 seed draws. Translation quantization uses a base-origin "
                "grid and nearest-even rounding after noise. Fit uses the first three poses only. The fourth pose is "
                "scored twice, with and without its own perturbation. Noise amplitudes and grid are synthetic examples. "
                "Finite seed ranges are neither uncertainty bounds nor measured hardware accuracy.")


if __name__ == "__main__":
    print(json.dumps(study(),indent=2,allow_nan=False))
