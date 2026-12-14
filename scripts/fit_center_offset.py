"""Fit fixed center height on 24 job 400 commands and test the unused angles."""
import json
from pathlib import Path

import numpy as np

from scripts.check_fixed_crown_offset import summarize
from scripts.sweep_half_turn import curve


def select(errors, offsets):
    if errors.ndim != 2 or errors.shape[0] != len(offsets) or not errors.shape[1] or not np.isfinite(errors).all():
        raise ValueError("Expected one finite training error vector per offset")
    costs = np.mean(np.abs(errors), axis=1)
    return min(range(len(offsets)), key=lambda i: (costs[i], abs(offsets[i]), offsets[i]))


def measure(data):
    def read(name):
        return json.loads((data / f"workcell-web-400-{name}.json").read_text())

    prior, hulls, hashes = map(read, ("fixed-offset", "roller-hulls", "stiffness"))
    axes = np.asarray(read("roller-width")["axes_xy_m"])
    i = prior["center"]
    group = slice(i-1, i+2)
    profiles = {}
    for key in ("source", "decoded"):
        if hulls[key]["sha256"] != hashes[key]["sha256"] or len(hulls[key]["xy_mm"]) != len(axes):
            raise ValueError("Mismatched profile set")
        profiles[key] = list(map(np.asarray, hulls[key]["xy_mm"][group]))
    angles = np.arange(720) / 2
    train = angles % 15 == 0
    offsets = list(range(-100, 101, 10))

    def trial(commands, shift_um):
        adjusted = axes[group].copy()
        adjusted[1, 1] += shift_um / 1e6
        return curve(profiles["decoded"], adjusted, commands, prior["settings"])

    source = curve(profiles["source"], axes[group], angles, prior["settings"])
    fitted = np.array([trial(angles[train], d) for d in offsets])
    errors = fitted - source[train]
    best = select(errors, offsets)
    held = angles[~train]
    raw = trial(held, 0)
    fixed = trial(held, offsets[best]) if offsets[best] else raw
    baseline = axes[group].copy()
    baseline[:, 1] += np.array(prior["vertical_shift_mm"]) / 1000
    previous = curve(profiles["decoded"], baseline, held, prior["settings"])
    # 175 degrees helped set the previous offsets, so omit it for a paired comparison.
    paired = held != 175
    return dict(new_majorities_deg=held[(raw <= .5) & (fixed > .5)].tolist(),
                removed_majorities_deg=held[(raw > .5) & (fixed <= .5)].tolist(),
                source_majorities=int((source > .5).sum()),
                job=prior["job"], center=i, settings=prior["settings"],
                training_degrees=angles[train].tolist(), offsets_um=offsets,
                training_mae=np.abs(errors).mean(axis=1).tolist(), chosen_um=offsets[best],
                training=summarize(angles[train], source[train], fitted[offsets.index(0)], fitted[best]),
                held_out=summarize(held, source[~train], raw, fixed),
                paired={name: summarize(held[paired], source[~train][paired], raw[paired], values[paired])
                        for name, values in (("single_angle", previous), ("multi_angle", fixed))})


if __name__ == "__main__":
    print(json.dumps(measure(Path("docs/physical_ai")), indent=2, allow_nan=False))
