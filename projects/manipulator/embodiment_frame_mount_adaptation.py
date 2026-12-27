"""Train a local mounting correction from synthetic frame-tagged demonstrations."""
import json
import math

import numpy as np

from . import embodiment_frame_demo_adapter as demo


# One illustrative remount and one unchanged-mount control, fixed before fitting.
YAW_DEG = (0, 15)


def observation(raw, jig, yaw_deg):
    """Return a displacement in the mounted sensor axes, in meters."""
    angle = math.radians(yaw_deg)
    c, s = math.cos(angle), math.sin(angle)
    remount = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
    nominal, _ = demo.frame(jig)
    return remount.T @ nominal.T @ (demo.vec(raw["goal_m"]) - demo.vec(raw["tool_m"]))


def fit_correction(observed, labels, gain):
    """Fit mounted-local to nominal-local orientation with fixed parent gain."""
    x, y = np.asarray(observed), np.asarray(labels)
    if (x.ndim != 2 or x.shape[1:] != (3,) or y.shape != x.shape or
            not np.isfinite(x).all() or not np.isfinite(y).all() or
            not math.isfinite(gain) or gain <= 0 or np.linalg.matrix_rank(x) != 3):
        raise ValueError("Unobservable mounting correction")
    u, _, vt = np.linalg.svd(y.T @ x)
    sign = 1 if np.linalg.det(u @ vt) > 0 else -1
    rotation = u @ np.diag([1, 1, sign]) @ vt
    if not np.allclose(gain * x @ rotation.T, y, atol=1e-12, rtol=0):
        raise ValueError("Training data inconsistent with an exact rigid mount")
    return rotation


def predict(base, adapter, delta, jig):
    if (demo.fmt.digest(base["body"]) != base["sha256"] or
            demo.fmt.digest(adapter["body"]) != adapter["sha256"] or
            adapter["body"]["parent"] != base["sha256"]):
        raise ValueError("Policy seal mismatch")
    delta = demo.vec(delta)
    if np.linalg.norm(delta) > base["body"]["radius_m"] + 1e-12:
        return {"frozen": None, "adapted": None}
    rotation, _ = demo.frame(jig)
    gain = base["body"]["gain"]
    corrected = np.asarray(adapter["body"]["rotation"]) @ delta
    return {"frozen": gain * (rotation @ delta), "adapted": gain * (rotation @ corrected)}


def report(root=demo.fmt.ROOT):
    train, teacher = demo.load(root, demo.TRAIN, "source_teacher_sha256")
    base = demo.fit([demo.encode_record(r, demo.TRAIN_FRAME) for r in train], teacher)
    registration = dict(training=demo.TRAIN, evaluation=demo.TEST, yaw_deg=YAW_DEG,
                        training_frame=demo.TRAIN_FRAME, evaluation_frame=demo.TEST_FRAME,
                        exclusion_m=.004, parent=base["sha256"], learned="one proper local rotation")
    registration_hash = demo.fmt.digest(registration)
    train_rotation, _ = demo.frame(demo.TRAIN_FRAME)
    labels = [train_rotation.T @ demo.vec(r["label_m"]) for r in train]
    models = {}
    for yaw in YAW_DEG:
        inputs = [observation(r, demo.TRAIN_FRAME, yaw) for r in train]
        rotation = fit_correction(inputs, labels, base["body"]["gain"])
        body = dict(parent=base["sha256"], source=demo.TRAIN, teacher=teacher,
                    training_pairs=demo.fmt.digest([[x.tolist(), y.tolist()] for x, y in zip(inputs, labels, strict=True)]),
                    rotation=rotation.tolist())
        models[yaw] = dict(body=body, sha256=demo.fmt.digest(body))
    heldout, evaluation_teacher = demo.load(root, demo.TEST, "teacher_sha256")
    if teacher != evaluation_teacher:
        raise ValueError("Different evaluation teacher")
    results = {}
    for yaw, model in models.items():
        rows = []
        for raw in heldout:
            gaps = {key: min(math.dist(raw[key], t[key]) for t in train)
                    for key in ("goal_m", "delta_m")}
            if min(gaps.values()) < registration["exclusion_m"]:
                raise ValueError("Overlapping curricula")
            delta = observation(raw, demo.TEST_FRAME, yaw)
            commands = predict(base, model, delta, demo.TEST_FRAME)
            rows.append(dict(lesson=demo.fmt.digest(raw), separation_m=gaps,
                             error_m={k: None if v is None else math.dist(v, raw["label_m"])
                                      for k, v in commands.items()}))
        summary = {}
        for key in ("frozen", "adapted"):
            errors = [r["error_m"][key] for r in rows if r["error_m"][key] is not None]
            summary[key] = dict(issued=len(errors), total=len(rows), max_error_m=max(errors, default=None),
                                mean_error_m=sum(errors)/len(errors) if errors else None)
        results[str(yaw)] = dict(model=model, rows=rows, summary=summary)
    return dict(schema="daedalus.frame_mount_adaptation.v1", registration=registration,
                registration_sha256=registration_hash, training_rows=len(train), cases=results,
                physical_outcome=None, scope="Offline synthetic noiseless mounting perturbation. Shared teacher. "
                "Second curriculum withheld from fit and previously evaluated. Known base tool position assumed; "
                "only relative Cartesian displacement is adapted. No design-specific demonstrations.")


if __name__ == "__main__":
    print(json.dumps(report(), sort_keys=True, indent=2, allow_nan=False))
