"""Check the fixed tray plan at the CAD entry and exit face planes."""
import argparse
import hashlib
import json
import math
from pathlib import Path


def check(directory):
    paths = [directory / f"workcell-web-400-{s}.json" for s in
             ("ring-alignment", "reference-plan", "datum-budget")]
    ring, plan, corrected = [json.loads(p.read_text()) for p in paths]
    hashes = [hashlib.sha256(p.read_bytes()).hexdigest() for p in paths]
    if plan["ring_record_sha256"] != hashes[0] or any(c["plan_sha256"] != hashes[1] for c in corrected):
        raise ValueError("Expected matching reference directions and corrections")
    assignments = {target: ref for t in plan["trays"] for target, ref in t["plan"]["assignments"].items()}
    shifts = {}
    for c in corrected:
        target = c["target"]
        assignments[target] = c["reference"]
        point = c["best_within_datum"]
        shifts[target] = (point["x_um"], point["z_um"])
    directions = {r["name"]: r["export"]["slope_xz"] for r in ring["bushings"]}
    if len(assignments) != 36 or set(assignments) != set(directions):
        raise ValueError("Expected the corrected plan covering all 36 bores")
    position_error, = {c["position_error_um"] for c in corrected}
    limit, = {c["datum_limit_um"] for c in corrected}
    rows = []
    for target, ref in sorted(assignments.items()):
        sx, sz = directions[ref]
        x, z = shifts.get(target, (0., 0.))
        # Line direction is (-sx, 1, -sz). The exit is 41 mm below entry.
        exit_xz = [x + 41000 * sx, z + 41000 * sz]
        stretch = math.sqrt(1 + sx*sx + sz*sz)
        faces = {}
        for name, delta in (("entry", (x, z)), ("exit", exit_xz)):
            distance = math.hypot(*delta)
            # At a fixed height the transverse uncertainty disk becomes an
            # ellipse with semiaxes e and e*stretch; it contains the e-disk.
            lower, upper = distance + position_error, distance + position_error * stretch
            faces[name] = dict(xz_um=delta, lower_um=lower, upper_um=upper,
                               verdict="pass" if upper <= limit else "fail" if lower > limit else "unresolved")
        rows.append(dict(target=target, reference=ref, **faces))
    return dict(job=400, input_sha256=dict(zip((p.name for p in paths), hashes)), depth_mm=41.,
                datum_limit_um=limit, transverse_error_um=position_error, sites=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    print(json.dumps(check(parser.parse_args().directory), indent=2, allow_nan=False))
