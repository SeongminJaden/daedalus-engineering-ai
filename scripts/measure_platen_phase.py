"""Compare synchronized roller phases with the platen held at nominal X."""
import hashlib
import json
from pathlib import Path

import numpy as np

from scripts.measure_platen_compliance import reactions
from scripts.measure_workcell_roller_turn import roller_profiles


def sweep(profiles, centers, travel_mm, samples):
    """Use row vectors, positive counterclockwise rotation from the stored mesh."""
    return at_angles(profiles, centers, travel_mm, np.arange(samples) * (360. / samples))


def at_angles(profiles, centers, travel_mm, degrees):
    rows = []
    for degree in degrees:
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


def mixed_profiles(ids, source, decoded, ids_from_web):
    return [web if roller in ids_from_web else original
            for roller, original, web in zip(ids, source, decoded, strict=True)]


def fit_support_shift(source, decoded, samples=720, *, fit_scale=False):
    """Fit translation and optional uniform scale from directional support differences."""
    theta = np.arange(samples) * (2*np.pi/samples)
    directions = np.column_stack((np.sin(theta), np.cos(theta)))
    reference = np.array([(source @ u).max() for u in directions])
    delta = np.array([(decoded @ u).max() for u in directions]) - reference
    if fit_scale:
        design = np.column_stack((directions, reference))
        coefficients, _, rank, _ = np.linalg.lstsq(design, delta, rcond=None)
        scale = float(1 + coefficients[2])
        if rank != 3 or scale <= 0:
            raise ValueError("Expected an identifiable positive profile scale")
        residual = delta - design @ coefficients
        return dict(shift_xy_mm=coefficients[:2].tolist(), scale=scale,
                    rms_after_mm=float(np.sqrt(np.mean(residual**2))))
    shift = np.linalg.lstsq(directions, delta, rcond=None)[0]
    residual = delta - directions @ shift
    return dict(shift_xy_mm=shift.tolist(), rms_before_mm=float(np.sqrt(np.mean(delta**2))),
                rms_after_mm=float(np.sqrt(np.mean(residual**2))))


def fit_support_phase(source, decoded, samples=720):
    """Search cyclic shifts of the sampled support function, refitting scale and XY."""
    theta = np.arange(samples) * (2*np.pi/samples)
    directions = np.column_stack((np.sin(theta), np.cos(theta)))
    reference = np.array([(source @ u).max() for u in directions])
    target = np.array([(decoded @ u).max() for u in directions])
    best = None
    for step in range(samples):
        design = np.column_stack((directions, np.roll(reference, -step)))
        coefficients, _, rank, _ = np.linalg.lstsq(design, target, rcond=None)
        if rank != 3 or coefficients[2] <= 0:
            continue
        rms = float(np.sqrt(np.mean((target - design @ coefficients)**2)))
        if best is None or rms < best["rms_after_mm"]:
            best = dict(rotation_deg=step*360/samples, shift_xy_mm=coefficients[:2].tolist(),
                        scale=float(coefficients[2]), rms_after_mm=rms)
    if best is None:
        raise ValueError("No identifiable positive-scale profile fit")
    return best


def triplet_sweep(profiles, axes, travel_mm, samples=144):
    """Center the same platen on each consecutive three-roller window."""
    if len(profiles) != len(axes) or len(axes) < 3 or samples < 2 or samples % 2:
        raise ValueError("Expected matching roller profiles and axes and an even phase count")
    rows = []
    for i in range(1, len(axes)-1):
        centers = (axes[i-1:i+2] - axes[i])*1000
        shares = sweep(profiles[i-1:i+2], centers, travel_mm, samples)
        rows.append(dict(center=i, full=summarize(shares), alternate=summarize(shares[::2]),
                         majority_steps=np.flatnonzero(shares[:, 1] > .5).tolist()))
    return rows


def measure(directory, data):
    prior = json.loads((data / "workcell-web-400-platen-compliance.json").read_text())
    axes = np.array(json.loads((data / "workcell-web-400-roller-width.json").read_text())["axes_xy_m"])
    ids = prior["rollers"]
    centers = (axes[ids] - axes[20])*1000
    result = dict(job=400, rollers=ids, full_load_travel_mm=.5, width_m=.3)
    profiles_by_asset = {}
    result["all_triplets"] = {}
    for key, name in (("source", "workcell.glb"), ("decoded", "decoded.glb")):
        path = directory / name
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if digest != prior[key]["sha256"]:
            raise ValueError(f"Digest mismatch for {name}")
        all_profiles = list(roller_profiles(path, axes, result["width_m"]))
        result["all_triplets"][key] = triplet_sweep(all_profiles, axes, result["full_load_travel_mm"])
        profiles = [all_profiles[i] for i in ids]
        profiles_by_asset[key] = profiles
        shares = sweep(profiles, centers, result["full_load_travel_mm"], 720)
        result[key] = dict(sha256=digest, half_degree=summarize(shares), one_degree=summarize(shares[::2]))
        if key == "decoded":
            web_majority = shares[:, 1] > .5
    # Complete the three-roller factorial with all six mixed profile sets.
    result["profile_controls"] = {}
    source, decoded = profiles_by_asset["source"], profiles_by_asset["decoded"]
    for ids_from_web in ((19,), (20,), (21,), (19, 20), (19, 21), (20, 21)):
        mixed = mixed_profiles(ids, source, decoded, ids_from_web)
        shares = sweep(mixed, centers, result["full_load_travel_mm"], 720)
        label = "web_" + "_".join(map(str, ids_from_web))
        overlap = np.count_nonzero(web_majority & (shares[:, 1] > .5))
        result["profile_controls"][label] = dict(**summarize(shares), shared_majority_angles=int(overlap))
    # Isolate a translation of the central profile without changing the two outer profiles.
    fit = fit_support_shift(source[1], decoded[1])
    controls = {}
    for label, center in (("shift_only", source[1] + fit["shift_xy_mm"]),
                          ("shift_removed", decoded[1] - fit["shift_xy_mm"])):
        shares = sweep([source[0], center, source[2]], centers, result["full_load_travel_mm"], 720)
        controls[label] = summarize(shares)
    result["roller_20_translation"] = dict(**fit, **controls)
    scaled = fit_support_shift(source[1], decoded[1], fit_scale=True)
    scale, shift = scaled["scale"], scaled["shift_xy_mm"]
    for label, center in (("fit_only", source[1]*scale + shift),
                          ("fit_removed", (decoded[1]-shift)/scale)):
        shares = sweep([source[0], center, source[2]], centers, result["full_load_travel_mm"], 720)
        scaled[label] = summarize(shares)
    result["roller_20_translation_and_scale"] = scaled
    phase = fit_support_phase(source[1], decoded[1])
    angle = np.radians(phase["rotation_deg"])
    c, s = np.cos(angle), np.sin(angle)
    rotation = np.array([[c, s], [-s, c]])
    fitted = (source[1] @ rotation)*phase["scale"] + phase["shift_xy_mm"]
    corrected = ((decoded[1] - phase["shift_xy_mm"]) @ rotation.T)/phase["scale"]
    for label, center in (("fit_only", fitted), ("fit_removed", corrected)):
        shares = sweep([source[0], center, source[2]], centers, result["full_load_travel_mm"], 720)
        phase[label] = summarize(shares)
    result["roller_20_similarity"] = phase
    return result


if __name__ == "__main__":
    print(json.dumps(measure(Path("artifacts/beta/complex-workcell-001"),
                             Path("docs/physical_ai")), indent=2, allow_nan=False))
