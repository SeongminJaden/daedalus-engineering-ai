"""Check pin diameter and transverse positioning tolerances on the frozen tray plan."""
import argparse
import hashlib
import json
import math
from pathlib import Path


def check(directory, od_plus_um, position_radius_um):
    if any(not math.isfinite(v) or v < 0 for v in (od_plus_um, position_radius_um)):
        raise ValueError("Provide finite nonnegative tolerance magnitudes")
    files = [directory / f"workcell-web-400-{key}.json"
             for key in ("tray-reference", "reference-plan", "reference-offset")]
    trials, plan, correction = [json.loads(path.read_text()) for path in files]
    hashes = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
    if (correction["plan_sha256"] != hashes[files[1].name]
            or trials["ring_record_sha256"] != plan["ring_record_sha256"]
            or any(r["sha256"] != plan["sha256"] or r["diameter_mm"] != plan["diameter_mm"]
                   for r in (trials, correction))):
        raise ValueError("Reference, plan and correction inputs differ")
    lookup = {(r["reference"], s["target"]): s for r in trials["trials"] for s in r["targets"]}
    nominal = {target: lookup[ref, target] for tray in plan["trays"]
               for target, ref in tray["plan"]["assignments"].items()}
    if (set(nominal) != {t for _, t in lookup} - {correction["target"]}
            or len(nominal) != 35):
        raise ValueError("Expected the single uncovered target in the reference plan")
    nominal[correction["target"]] = correction["best_sample"]
    sites = []
    for name, row in sorted(nominal.items()):
        # Union of possible tool sections is a disk enlarged by the position radius.
        margin = min(row["original_um"], row["export_um"])
        sites.append(dict(target=name, nominal_margin_um=margin,
                          worst_margin_um=margin - od_plus_um / 2 - position_radius_um))
    weakest = min(sites, key=lambda s: s["worst_margin_um"])
    return dict(job=400, input_sha256=hashes, pin_diameter_mm=plan["diameter_mm"],
                od_plus_um=od_plus_um, transverse_position_radius_um=position_radius_um,
                corrected_target=correction["target"], weakest=weakest,
                passing=sum(s["worst_margin_um"] > 0 for s in sites), sites=sites)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("evidence_directory", type=Path)
    parser.add_argument("--od-plus-um", type=float, required=True)
    parser.add_argument("--position-radius-um", type=float, required=True)
    args = parser.parse_args()
    print(json.dumps(check(args.evidence_directory, args.od_plus_um, args.position_radius_um), indent=2))
