"""Compare vertical and full-ring-guided pin passage through every job 400 bushing."""
import argparse
import hashlib
import json
import math
from pathlib import Path

from scripts.compare_bushing_context import guided_margin_um, ring_alignments
from scripts.measure_bushing_probe_tilt import bushings


def common_pin(report, candidates_mm, radial_reserve_um, od_plus_um):
    """Screen nominal pin stock at maximum OD across all measured sites."""
    if not candidates_mm or any(not math.isfinite(d) or d <= 0 for d in candidates_mm):
        raise ValueError("Provide finite positive nominal pin diameters")
    if any(not math.isfinite(x) or x < 0 for x in (radial_reserve_um, od_plus_um)):
        raise ValueError("Expected nonnegative finite radial reserve and upper OD tolerance")
    scenarios = {}
    for name, variant, field in (("source_vertical", "source", "vertical_margin_um"),
                                 ("export_vertical", "export", "vertical_margin_um"),
                                 ("export_guided", "export", "guided_margin_um"),
                                 ("source_export_guided", "export", "guided_margin_on_source_um")):
        sites = report["bushings"]
        limits = {r["name"]: report["diameter_mm"] + (2 * (r[variant][field] - radial_reserve_um)
                                                       - od_plus_um) / 1000 for r in sites}
        limiting = min(limits, key=limits.get)
        scenarios[name] = dict(max_nominal_diameter_mm=limits[limiting], limiting_site=limiting,
                               candidates=[dict(nominal_mm=d, failing_sites=sorted(
                                   site for site, limit in limits.items() if d > limit))
                                           for d in sorted(set(candidates_mm))])
    return dict(sha256=report["sha256"], job=report["job"], sites=len(report["bushings"]),
                radial_reserve_um=radial_reserve_um, od_plus_um=od_plus_um, scenarios=scenarios)


def measure(directory):
    source_path = directory / "workcell.glb"
    export_path = directory / "decoded.glb"
    source, export = bushings(source_path), bushings(export_path)
    if len(source) != 36 or set(source) != set(export):
        raise ValueError("Expected 36 matching bushing names")
    rows = []
    for name, original in sorted(source.items()):
        pivot = original.bounds.mean(axis=0)
        pivot[1] = .787  # Common top-face CAD datum.
        row = dict(name=name, pivot_m=pivot.tolist())
        for key, part in (("source", original), ("export", export[name])):
            ring = ring_alignments(part, original, pivot)
            full, = (fit for fit in ring["fits"] if len(fit["sites"]) == 16)
            row[key] = dict(vertical_margin_um=guided_margin_um(part, pivot, [0., 0.], 9.6),
                            slope_xz=full["slope_xz"], tilt_deg=full["tilt_deg"],
                            guided_margin_um=full["margin_on_own_mesh_um"],
                            guided_margin_on_source_um=full["margin_on_source_um"])
        rows.append(row)
    return dict(job=400, diameter_mm=19.2, ring_radius_mm=15, ring_sites=16,
                sha256={p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                        for p in (source_path, export_path)}, bushings=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--pin-candidates-mm", nargs="+", type=float)
    parser.add_argument("--radial-reserve-um", type=float, default=0.)
    parser.add_argument("--od-plus-um", type=float, default=0.)
    args = parser.parse_args()
    if not args.pin_candidates_mm and (args.radial_reserve_um or args.od_plus_um):
        parser.error("Provide pin candidates to screen a radial reserve or OD tolerance")
    result = measure(args.directory)
    if args.pin_candidates_mm:
        result = common_pin(result, args.pin_candidates_mm, args.radial_reserve_um, args.od_plus_um)
    print(json.dumps(result, indent=2, allow_nan=False))
