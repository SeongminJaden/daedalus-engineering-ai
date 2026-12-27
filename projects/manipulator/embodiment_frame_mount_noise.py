"""Paired offline mounting-correction robustness with disjoint synthetic noise streams."""
import json
import math

import numpy as np
from scipy.spatial.transform import Rotation

from . import embodiment_frame_mount_adaptation as mount

demo = mount.demo
TRAIN_SEED = 1091
EVAL_SEEDS = (2081, 2083, 2087, 2089)
SIGMA_M = .001
YAW_DEG = 15


def sensor_rows(rows, jig, seed):
    observed = np.array([mount.observation(row, jig, YAW_DEG) for row in rows])
    if seed is None:
        return observed
    rng = np.random.Generator(np.random.PCG64(seed))
    return observed + rng.normal(0, SIGMA_M, observed.shape)


def fit_models(rows, teacher):
    base = demo.fit([demo.encode_record(r, demo.TRAIN_FRAME) for r in rows], teacher)
    nominal, _ = demo.frame(demo.TRAIN_FRAME)
    labels = np.array([nominal.T @ demo.vec(r["label_m"]) for r in rows])
    gain = base["body"]["gain"]
    models = {}
    for name, seed in (("clean_trained", None), ("noise_trained", TRAIN_SEED)):
        x = sensor_rows(rows, demo.TRAIN_FRAME, seed)
        if seed is None:
            rotation = mount.fit_correction(x, labels, gain)
        else:
            if np.linalg.matrix_rank(labels.T @ x) != 3:
                raise ValueError("Unobservable training fit")
            rotation = Rotation.align_vectors(labels, gain * x)[0].as_matrix()
        body = dict(parent=base["sha256"], rotation=rotation.tolist(), training_source=demo.TRAIN,
                    training_pairs_sha256=demo.fmt.digest([x.tolist(), labels.tolist()]),
                    training_noise_seed=seed, training_noise_sigma_m=SIGMA_M if seed is not None else 0)
        models[name] = dict(body=body, sha256=demo.fmt.digest(body))
    return base, models


def report(root=demo.fmt.ROOT):
    if TRAIN_SEED in EVAL_SEEDS or len(set(EVAL_SEEDS)) != len(EVAL_SEEDS):
        raise ValueError("Noise streams must be disjoint")
    plan = dict(train=demo.TRAIN, evaluation=demo.TEST, train_seed=TRAIN_SEED, eval_seeds=EVAL_SEEDS,
                clean_control=True, noise="PCG64 iid Gaussian added once to local XYZ displacement",
                sigma_per_axis_m=SIGMA_M, yaw_deg=YAW_DEG, minimum_separation_m=.004,
                train_frame=demo.TRAIN_FRAME, eval_frame=demo.TEST_FRAME)
    train, teacher = demo.load(root, demo.TRAIN, "source_teacher_sha256")
    base, models = fit_models(train, teacher)
    heldout, other = demo.load(root, demo.TEST, "teacher_sha256")
    if other != teacher or any(math.dist(row[key], t[key]) < plan["minimum_separation_m"]
                               for row in heldout for t in train for key in ("goal_m", "delta_m")):
        raise ValueError("Evaluation curriculum failed admission")
    cases = []
    for seed in (None, *EVAL_SEEDS):
        rows = []
        for label, delta in zip(heldout, sensor_rows(heldout, demo.TEST_FRAME, seed), strict=True):
            commands = {}
            for name, model in models.items():
                prediction = mount.predict(base, model, delta, demo.TEST_FRAME)
                commands[name] = prediction["adapted"]
                commands["frozen"] = prediction["frozen"]
            rows.append(dict(lesson=demo.fmt.digest(label), observed_delta_m=delta.tolist(),
                             support_margin_m=float(base["body"]["radius_m"] - np.linalg.norm(delta)),
                             error_m={k: None if v is None else math.dist(v, label["label_m"])
                                      for k, v in commands.items()}))
        cases.append(dict(seed=seed, rows=rows))
    summary = {}
    for group, subset in (("clean_control", cases[:1]), ("noisy_evaluation", cases[1:])):
        summary[group] = {}
        for name in ("frozen", *models):
            values = [row["error_m"][name] for case in subset for row in case["rows"]]
            issued = [e for e in values if e is not None]
            summary[group][name] = dict(total=len(values), issued=len(issued), abstained=len(values)-len(issued),
                                        mean_issued_error_m=sum(issued)/len(issued) if issued else None,
                                        max_issued_error_m=max(issued, default=None))
    return dict(schema="daedalus.frame_mount_noise.v1", plan=plan, plan_sha256=demo.fmt.digest(plan),
                parent=base["sha256"], models=models, cases=cases, summary=summary, physical_outcome=None,
                scope="Independent noise draws over the same 18 previously reused synthetic lessons. "
                "Exact shared teacher labels. Known tool position. Sensor error and rigid mount are illustrative.")


if __name__ == "__main__":
    print(json.dumps(report(), indent=2, sort_keys=True, allow_nan=False))
