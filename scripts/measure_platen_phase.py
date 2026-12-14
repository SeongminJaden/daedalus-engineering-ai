"""Compare synchronized roller phases with the platen held at nominal X."""
import hashlib
import json
from pathlib import Path

import numpy as np

from scripts.measure_platen_compliance import reactions
from scripts.measure_workcell_roller_turn import roller_profiles


def sweep(profiles, centers, travel_mm, samples):
    """Use row vectors, positive counterclockwise rotation from the stored mesh."""
    rows = []
    for degree in np.arange(samples) * (360. / samples):
        angle = np.radians(degree)
        c, s = np.cos(angle), np.sin(angle)
        rotation = np.array([[c, s], [-s, c]])
        lanes = [center + points @ rotation for center, points in zip(centers, profiles, strict=True)]
        rows.append(reactions(lanes, travel_mm)["shares"])
    return np.array(rows)


def summarize(shares):
    middle = shares[:, 1]
    peak = int(middle.argmax())
    return dict(samples=len(shares), all_above_two_percent=int((shares.min(axis=1) > .02).sum()),
                middle_above_half=int((middle > .5).sum()), middle_median=float(np.median(middle)),
                middle_peak_deg=peak*360/len(shares), shares_at_middle_peak=shares[peak].tolist())


def measure(directory, data):
    prior = json.loads((data / "workcell-web-400-platen-compliance.json").read_text())
    axes = np.array(json.loads((data / "workcell-web-400-roller-width.json").read_text())["axes_xy_m"])
    ids = prior["rollers"]
    centers = (axes[ids] - axes[20])*1000
    result = dict(job=400, rollers=ids, full_load_travel_mm=.5, width_m=.3)
    for key, name in (("source", "workcell.glb"), ("decoded", "decoded.glb")):
        path = directory / name
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if digest != prior[key]["sha256"]:
            raise ValueError(f"Digest mismatch for {name}")
        profiles = [lane for i, lane in enumerate(roller_profiles(path, axes, result["width_m"])) if i in ids]
        shares = sweep(profiles, centers, result["full_load_travel_mm"], 720)
        result[key] = dict(sha256=digest, half_degree=summarize(shares), one_degree=summarize(shares[::2]))
    return result


if __name__ == "__main__":
    print(json.dumps(measure(Path("artifacts/beta/complex-workcell-001"),
                             Path("docs/physical_ai")), indent=2, allow_nan=False))
