"""Bound transverse placement error for both frozen 36-site pin plans."""
import argparse
import hashlib
import json
import math
from pathlib import Path


def check(directory):
    files = [directory / f"workcell-web-400-{suffix}.json"
             for suffix in ("midpoint-references", "two-face-diameters", "ring-alignment")]
    mid, diameters, ring = [json.loads(p.read_text()) for p in files]
    by_pair = {(s["target"], s["reference"]): s for s in mid["sites"]}
    sites = {s["name"]: s for s in ring["bushings"]}
    depth_um = diameters["depth_mm"] * 1000
    e0 = mid["transverse_error_um"]
    if hashlib.sha256(files[2].read_bytes()).hexdigest() != diameters["ring_sha256"]:
        raise ValueError("Expected original ring directions")
    plans = []
    for nominal, last_ref in ((19.17, 5), (19.19, 1)):
        rows = []
        for name in sorted(sites):
            tray = int(name.split("-")[1])
            ref = f"bushing-{tray}-{(0,3,3,5)[tray]}"
            if name == diameters["target"]:
                trial = diameters["trials"][last_ref]
                ref = trial["reference"]
                witness = trial["nominal_contact_diameter_mm"]["witness"]
                shift = witness["xz_um"]
                gap = witness["margin_um"]
            else:
                base = by_pair[name,ref]
                shift = base["shift_xz_um"]
                gap = min(base["original_margin_um"], base["export_margin_um"])
            sx, sz = sites[ref]["export"]["slope_xz"]
            x, z = shift
            distance = max(math.hypot(x,z), math.hypot(x+depth_um*sx,z+depth_um*sz))
            datum_budget = mid["datum_limit_um"] - distance
            # The face-plane error ellipse contains the e-disk and is contained
            # in the e*stretch disk. Contact at the clearance limit is excluded.
            stretch = math.hypot(1., sx, sz)
            clearance_budget = gap + e0 + 500*(ring["diameter_mm"]-nominal)
            rows.append(dict(target=name, reference=ref, entry_xz_um=shift,
                             clearance_limit_um=clearance_budget,
                             datum_lower_um=datum_budget/stretch, datum_upper_um=datum_budget))
        lower = min(min(r["clearance_limit_um"], r["datum_lower_um"]) for r in rows)
        upper = min(min(r["clearance_limit_um"], r["datum_upper_um"]) for r in rows)
        plans.append(dict(nominal_mm=nominal, lower_um=lower, upper_um=upper, sites=rows))
    return dict(job=400, input_sha256={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in files},
                od_plus_um=10, datum_limit_um=mid["datum_limit_um"], plans=plans)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    print(json.dumps(check(parser.parse_args().directory), indent=2, allow_nan=False))
