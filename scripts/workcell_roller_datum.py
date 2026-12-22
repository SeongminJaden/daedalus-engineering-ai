"""Compare absolute depth and paired pin references under common camera bias."""
from hashlib import sha256
import json

import numpy as np

from scripts import workcell_roller_camera as camera

PARENT = "ba141765be571d2da60ea22b2277ec1d68cfdd05b82c7867068eeb6b6a0da18e"


def residuals(delta):
    # Nine corresponding patch offsets per site. The two pin sites flank each roller.
    if delta.shape != (24, 3, 9) or not np.isfinite(delta).all():
        raise ValueError("Incomplete roller and pin patches")
    return delta[:, 0], delta[:, 0] - delta[:, 1:].mean(axis=1)


def observations():
    raw = (camera.ROOT / "workcell-roller-camera-v1.json").read_bytes()
    if sha256(raw).hexdigest() != PARENT:
        raise ValueError("Changed camera archive")
    baseline = json.loads(raw)["cases"]
    _, flat, shared, points, axes = camera.inputs()
    lookup = {p[0]: p for p in camera.sites()}
    queries = [lookup[name] for i in range(24) for name in
               (f"roller-{i:02d}", f"pin-{i:02d}-0", f"pin-{i:02d}-1")]

    def observe(data, angle, wrong=False):
        depth, labels = camera.observe(data, points, axes, angle, wrong, queries=queries)
        if not np.all(labels == np.array([q[0] for q in queries])[:, None]):
            raise ValueError("Unexpected patch owner")
        return depth.reshape(24, 3, 9)

    for angle in (.05, 1.):
        reference = observe(flat, angle)
        for wrong in (False, True):
            delta = (observe(shared, angle, wrong) - reference) * 1000
            rows = [r for r in baseline if r["degrees"] == angle and r["wrong_pivot"] == wrong]
            truth = np.array([r["misaligned"] for r in rows])
            if not np.allclose(abs(delta[:, 0]).max(axis=1), [r["peak_depth_mm"] for r in rows],
                               rtol=0, atol=1e-9):
                raise ValueError("Camera baseline mismatch")
            yield angle, wrong, delta, truth


def study():
    cases = []
    for angle, wrong, delta, truth in observations():
        for bias in (-.6, 0., .6):
            for method, error in zip(("absolute", "paired"), residuals(delta + bias), strict=True):
                peak = abs(error).max(axis=1)
                for limit in (.5, .1):
                    flags = peak > limit
                    cases.append(dict(degrees=angle, wrong_pivot=wrong, bias_mm=bias,
                                      method=method, limit_mm=limit,
                                      missed=np.flatnonzero(truth & ~flags).tolist(),
                                      false_alarm=np.flatnonzero(~truth & flags).tolist()))
    return dict(schema="daedalus.roller_datum.v1", parent_sha256=PARENT, cases=cases,
                scope="Offline shared minus flat depths with one additive offset on the shared "
                "camera. Compare nine rays per roller with corresponding offsets at both fixed pins. "
                "Truth uses 0.1 mm axis deviation. No differential noise or registration errors.")


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, allow_nan=False))
