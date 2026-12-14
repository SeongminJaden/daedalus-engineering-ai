"""Separate fitted center and scale from residual roller form in WEB job 400."""
import json
from pathlib import Path

import numpy as np

from scripts.check_roller_stiffness import samples
from scripts.measure_platen_phase import fit_support_phase, fit_support_shift
from scripts.validate_restoration_rates import compare


def controls(source, decoded):
    fit = fit_support_shift(source, decoded, fit_scale=True)
    shift, scale = np.array(fit["shift_xy_mm"]), fit["scale"]
    return fit, dict(web=decoded, shift_only=source+shift, scale_only=source*scale,
                     fitted=source*scale+shift, recentered=decoded-shift,
                     residual=(decoded-shift)/scale)


def phase_controls(source, decoded):
    fits = [dict(samples=n, **fit_support_phase(source, decoded, samples=n))
            for n in (720, 1440, 2880)]
    fit = fits[0]
    angle = np.radians(fit["rotation_deg"])
    c, s = np.cos(angle), np.sin(angle)
    rotation = np.array([[c, s], [-s, c]])
    shift, scale = np.array(fit["shift_xy_mm"]), fit["scale"]
    return dict(grid=fits), dict(web=decoded, fitted=(source @ rotation)*scale+shift,
                                 residual=((decoded-shift)/scale) @ rotation.T)


def replay(source, variants, axes, degrees, study, limit):
    travels = [t["travel_mm"] for t in study["trials"] if t["center"] == 6]

    def rows(middle):
        lanes = [source[0], middle, source[2]]
        return [dict(r, travel_mm=t) for t in travels for r in
                samples(lanes, axes, degrees, study["offsets_deg"], t, study["rates"])]

    ref = rows(source[1])
    results, failures = {}, {}
    for name, points in variants.items():
        trial = rows(points)
        result = compare(ref, trial, limit)
        errors = [abs(a["share"]-b["share"]) for a, b in zip(ref, trial, strict=True)]
        result["worst"]["travel_mm"] = ref[errors.index(max(errors))]["travel_mm"]
        failures[name] = {i for i, error in enumerate(errors) if error > limit}
        results[name] = result
    for name, indices in failures.items():
        results[name]["also_failed_web"] = len(indices & failures["web"])
    return results


def measure(data, phase=False):
    def read(name):
        return json.loads((data / f"workcell-web-400-{name}.json").read_text())

    prior, study, hulls, hashes = map(read, ("rate-shifted", "restoration-rates",
                                           "roller-hulls", "stiffness"))
    axes = np.asarray(read("roller-width")["axes_xy_m"])
    for key in ("source", "decoded"):
        if hulls[key]["sha256"] != hashes[key]["sha256"] or len(hulls[key]["xy_mm"]) != len(axes):
            raise ValueError("Mismatched profile set")
    half, = [r for r in prior["results"] if r["degrees"] == 187.1875]
    results = []
    for i in half["failing_centers"]:
        if set(range(i-1, i+2))-set(prior["fixed"]) != {i}:
            raise ValueError("Expected one decoded middle profile")
        group = slice(i-1, i+2)
        source = list(map(np.asarray, hulls["source"]["xy_mm"][group]))
        fit, variants = (phase_controls if phase else controls)(
            source[1], np.asarray(hulls["decoded"]["xy_mm"][i]))
        cases = []
        angles = [half["degrees"]-180, half["degrees"]]
        if phase:
            angles.append(half["degrees"] + fit["grid"][0]["rotation_deg"])
        for degrees in dict.fromkeys(angles):
            reports = replay(source, variants, axes[group], degrees, study, prior["limit"])
            expected = half["exceeded_by_center"][prior["active_centers"].index(i)] if degrees == half["degrees"] else 0
            if degrees in angles[:2] and reports["web"]["exceeded"] != expected:
                raise ValueError("Unexpected baseline count")
            cases.append(dict(degrees=degrees, reports=reports))
        results.append(dict(center=i, fit=fit, cases=cases))
    return dict(job=prior["job"], limit=prior["limit"], results=results)


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--phase", action="store_true", help="Fit rotation as well as shift and scale")
    print(json.dumps(measure(Path("docs/physical_ai"), parser.parse_args().phase), indent=2, allow_nan=False))
