"""Resolve uncertain job 400 crown calls with a wider patch on the same aligned depth field."""
import argparse
import json
from pathlib import Path

import numpy as np

from scripts.evaluate_crown_registration import DATA, classify_interval, evaluate
from scripts.evaluate_workcell_pin_relief import relief_mm


DECK_BAND_MM = (739., 741.)


def reconcile(crown, relief):
    """Use the secondary result for abstentions; flag contradictory definite calls."""
    if crown == "indeterminate":
        return relief
    if relief in (crown, "indeterminate"):
        return crown
    return "conflict"


def compatible_backing(low, high, error_mm):
    """Require the entire fifth-percentile height interval inside the nominal deck band."""
    return (low - error_mm >= DECK_BAND_MM[0]) & (high + error_mm <= DECK_BAND_MM[1])


def deck_mm(patches):
    return 1000 * np.percentile(patches, 5, axis=(-2, -1))


def datum_interval(observed_mm, nominal_mm, error_mm):
    """Intersect reference bounds for a shared vertical translation, or abstain."""
    values = np.asarray(observed_mm)
    if values.shape != (4,) or not np.isfinite(values).all():
        return None
    low = float(values.max() - nominal_mm - error_mm)
    high = float(values.min() - nominal_mm + error_mm)
    return [low, high] if low <= high else None


def isolated_controls(directory, report, *, register_rails=False, asset="source"):
    from scripts.measure_roller_background_transfer import crown_height_mm
    from scripts.measure_roller_visibility import depth_map, load_inputs

    meshes, hashes = load_inputs(directory)
    expected = json.loads((DATA / "roller-web-405-visibility.json").read_text())["sha256"]
    if hashes != expected:
        raise ValueError("Unexpected isolated roller geometry")
    if asset not in ("source", "export"):
        raise ValueError("Unknown isolated geometry")
    parts = meshes[asset]
    references = []
    interval = None
    if register_rails:
        if "deck_band_mm" not in report:
            raise ValueError("Rail registration requires the backing check")
        for x in (.3, .9):
            for rail, z in enumerate((.015, -.415)):
                depth, owners = depth_map(parts, [x, .8, z], 1, 1, .0005, (4, 4))
                if not np.all(owners == f"rail-{rail}"):
                    raise ValueError("Reference rays missed their expected rail surface")
                observed = float(1000 * np.median(depth) + report.get("datum_bias_mm", 0.))
                references.append(dict(x_m=x, z_m=z, observed_y_mm=observed))
        interval = datum_interval([r["observed_y_mm"] for r in references], 800., report["height_error_mm"])
    rows = []
    for side, z in enumerate((.0025, -.4025)):
        raw, _ = depth_map(parts, [.6, .78, z], 1, 1)
        for height_mm in (740, 775):
            if raw[np.isfinite(raw)].min() <= height_mm / 1000:
                raise ValueError("Backing plane intersects the visible source")
            image = np.maximum(raw, height_mm / 1000)
            for radius in (0, 8):
                offsets = range(-radius, radius + 1)
                observed = image + report.get("datum_bias_mm", 0.) / 1000
                scores = [(crown_height_mm(observed, x_px=x, z_px=z_shift),
                           relief_mm(observed[8-z_shift:24-z_shift, 8+x:40+x]))
                          for x in offsets for z_shift in offsets]
                scores = np.asarray(scores)
                limits = np.array([report["crown_threshold_mm"], report["relief_threshold_mm"]])
                crown, relief = classify_interval(scores.min(axis=0), scores.max(axis=0), limits,
                                                  report["height_error_mm"]).tolist()
                row = dict(site=f"pin-12-{side}", backing_mm=height_mm, max_abs_xz_px=radius,
                                 crown=crown, relief=relief, combined=reconcile(crown, relief))
                if "deck_band_mm" in report:
                    decks = [deck_mm(observed[8-dz:24-dz, 8+x:40+x]) for x in offsets for dz in offsets]
                    ok = bool(compatible_backing(min(decks), max(decks), report["height_error_mm"]))
                    row.update(deck_compatible=ok, gated=row["combined"] if ok else crown)
                    if register_rails:
                        registered = interval is not None and bool(compatible_backing(
                            min(decks) - interval[1], max(decks) - interval[0], report["height_error_mm"]))
                        row.update(registered_deck_compatible=registered,
                                   registered_decision=row["combined"] if registered else crown)
                rows.append(row)
    row_key = "intact_source_controls" if asset == "source" else "export_sites"
    result = dict(job=405, sha256=hashes, **{row_key: rows})
    if register_rails:
        result.update(nominal_rail_y_mm=800., reference_patches=references, estimated_bias_mm=interval)
    return result


def compare(height_error_mm, *, check_deck=False, datum_bias_mm=0.):
    if not np.isfinite(datum_bias_mm) or (datum_bias_mm and not check_deck):
        raise ValueError("A simulated datum offset must be finite and requires the deck check")
    primary = evaluate(height_error_mm=height_error_mm)
    uncertainty = primary["uncertainty"]
    with np.load(DATA / "workcell-web-400-pin-rasters.npz", allow_pickle=False) as data:
        intact = relief_mm(data["source_y_m"]).min()
        removed = relief_mm(data["removed_y_m"]).max()
        if removed >= intact:
            raise ValueError("Relief calibration controls overlap")
        threshold = float((intact + removed) / 2)
        export = data["export_y_m"]
        grid = np.array([[relief_mm(export[:, 8-z:24-z, 8+x:40+x]) for x in range(-8, 9)]
                         for z in range(-8, 9)])
        if check_deck:
            decks = np.array([[deck_mm(export[:, 8-z:24-z, 8+x:40+x]) + datum_bias_mm for x in range(-8, 9)]
                              for z in range(-8, 9)])
    windows = []
    for window in uncertainty["windows"]:
        radius = window["max_abs_z_px"]
        subset = grid[8-radius:9+radius]
        low, high = subset.min(axis=(0, 1)), subset.max(axis=(0, 1))
        secondary = classify_interval(low, high, threshold, height_error_mm)
        crown = window["decisions"]
        combined = [reconcile(c, s) for c, s in zip(crown, secondary, strict=True)]
        windows.append(dict(max_abs_z_px=radius, crown=crown, relief=secondary.tolist(),
                            combined=combined, resolved=sum(c == "indeterminate" and r in ("present", "absent")
                                                            for c, r in zip(crown, combined, strict=True))))
        if check_deck:
            band = decks[8-radius:9+radius]
            ok = compatible_backing(band.min(axis=(0, 1)), band.max(axis=(0, 1)), height_error_mm)
            windows[-1].update(deck_compatible=ok.tolist(), gated=np.where(ok, combined, crown).tolist())
    result = dict(job=400, sha256=primary["sha256"], sites=uncertainty["sites"], pitch_m=primary["pitch_m"],
                height_error_mm=height_error_mm, max_abs_x_px=8, relief_threshold_mm=threshold,
                crown_threshold_mm=primary["threshold_mm"], windows=windows)
    if check_deck:
        result["deck_band_mm"] = list(DECK_BAND_MM)
    if datum_bias_mm:
        result["datum_bias_mm"] = datum_bias_mm
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--height-error-mm", type=float, default=.1)
    parser.add_argument("--isolated-control", type=Path, help="Directory with the two archived job 405 GLBs")
    parser.add_argument("--check-deck", action="store_true", help="Enable relief only within the nominal deck-height band")
    parser.add_argument("--datum-bias-mm", type=float, default=0., help="Simulated uniform height offset from the CAD datum")
    parser.add_argument("--rail-datum", action="store_true", help="Use four isolated rail patches to bound a vertical offset")
    parser.add_argument("--isolated-asset", choices=("source", "export"), default="source",
                        help="Geometry used for both the reference patches and the pin views")
    args = parser.parse_args()
    if args.isolated_asset == "export" and not args.isolated_control:
        parser.error("--isolated-asset export requires --isolated-control")
    if args.rail_datum and not (args.isolated_control and args.check_deck):
        parser.error("--rail-datum requires --isolated-control and --check-deck")
    result = compare(args.height_error_mm, check_deck=args.check_deck, datum_bias_mm=args.datum_bias_mm)
    if args.isolated_control:
        result["isolated_control"] = isolated_controls(args.isolated_control, result, register_rails=args.rail_datum, asset=args.isolated_asset)
    print(json.dumps(result, allow_nan=False))
