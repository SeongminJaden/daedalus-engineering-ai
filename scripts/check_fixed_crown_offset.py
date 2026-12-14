"""Test whether one vertical registration transfers across roller angles."""
import json
from pathlib import Path

import numpy as np

from scripts.sweep_half_turn import curve


def summarize(angles, source, raw, fixed):
    if any(a.shape != angles.shape or not np.isfinite(a).all() for a in (raw, source, fixed)):
        raise ValueError("Expected finite paired shares")
    before, after = abs(raw-source), abs(fixed-source)
    peak = int(after.argmax())
    return dict(samples=len(angles), improved=int((after < before).sum()),
                mean_abs_before=float(before.mean()), mean_abs_after=float(after.mean()),
                peak_abs_before=float(before.max()), peak_abs_after=float(after.max()),
                above_half_before=int((raw > .5).sum()), above_half_after=int((fixed > .5).sum()),
                unloaded_before=int((raw == 0).sum()), unloaded_after=int((fixed == 0).sum()),
                worst=dict(degrees=float(angles[peak]), source=float(source[peak]),
                           raw=float(raw[peak]), fixed=float(fixed[peak])))


def measure(data):
    def read(name):
        return json.loads((data / f"workcell-web-400-{name}.json").read_text())

    prior, hulls, hashes = map(read, ("triplet-crowns", "roller-hulls", "stiffness"))
    axes = np.asarray(read("roller-width")["axes_xy_m"])
    center = prior["center"]
    group = slice(center - 1, center + 2)
    profiles = {}
    for key in ("source", "decoded"):
        if hulls[key]["sha256"] != hashes[key]["sha256"] or len(hulls[key]["xy_mm"]) != len(axes):
            raise ValueError("Mismatched profile set")
        profiles[key] = list(map(np.asarray, hulls[key]["xy_mm"][group]))
    src, web = (prior["results"][key][0] for key in ("source", "decoded"))
    if src["degrees"] != web["degrees"] or src["degrees"] != 175.:
        raise ValueError("Expected matched 175 degree calibration")
    shift = (np.array(src["xy_mm"]) - np.array(web["xy_mm"]))[:, 1]
    fixed_axes = axes[group].copy()
    fixed_axes[:, 1] += shift / 1000
    angles = np.arange(720) / 2
    commands = np.r_[angles, np.linspace(175.01, 175.5, 50)]
    source, raw, fixed = [curve(profiles[key], xy, commands, prior["settings"])
                          for key, xy in (("source", axes[group]), ("decoded", axes[group]),
                                          ("decoded", fixed_axes))]
    i = 350
    if max(abs(source[i]-src["shares"][1]), abs(raw[i]-web["shares"][1])) > 1e-10:
        raise ValueError("Unmatched calibration")
    rest = np.flatnonzero(angles != 175.)
    local = np.arange(len(angles), len(commands))
    def report(ids):
        return summarize(commands[ids], source[ids], raw[ids], fixed[ids])
    return dict(job=prior["job"], center=center, settings=prior["settings"],
                vertical_shift_mm=shift.tolist(), calibration=report([i]),
                nearby=report(local), other_half_degree_commands=report(rest))


if __name__ == "__main__":
    print(json.dumps(measure(Path("docs/physical_ai")), indent=2, allow_nan=False))
