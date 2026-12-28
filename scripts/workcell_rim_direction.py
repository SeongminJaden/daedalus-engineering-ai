"""Choose one fixed grid across discrete synthetic bushing offset directions."""
from hashlib import sha256
import json
import math

from scripts import workcell_rim_alias as alias

t = alias.transfer


def shared_grid(cases):
    if not cases:
        return None
    return next((n for n in range(128, 4097, 128)
                 if all(not alias.phase.gaps(arcs, n) for arcs in cases)), None)


def report():
    raw = (t.ROOT / "complex-workcell-001.glb").read_bytes()
    pin = t.PRIOR.pixels.archive("workcell-pin-visibility-400.json", t.PRIOR.PIN)
    if sha256(raw).hexdigest() != pin["source_sha256"] or pin["pin_diameter_mm"] != 19.96:
        raise ValueError("Changed source or pin")
    src = t.PRIOR.pixels.labels.load(raw)
    box = t.PRIOR.bounds(src, alias.SITE)
    axis = box.mean(axis=0)[[0, 2]]
    rows = []
    for um in (17, 18):
        cases, first = {}, {}
        for deg in range(0, 360, 15):
            theta = math.radians(deg)
            mesh = src.geometry[alias.SITE].copy()
            mesh.apply_translation([um*1e-6*math.cos(theta), 0, um*1e-6*math.sin(theta)])
            check = t.check(mesh, box, 128)
            depth = check["depth_mm"]
            if depth is not None:
                first[str(deg)] = check["refinement"] and check["refinement"]["total"]
                floor = box[1, 1] - (depth[0]+.05)/1000
                cases[deg] = alias.phase.rim_arcs(mesh, axis, .00998, floor)
        largest = max(first.values()) if first and None not in first.values() else None
        misses = None if not largest else [k for k, v in cases.items() if alias.phase.gaps(v, largest)]
        rows.append(dict(translation_um=um, first_by_contact_deg=first,
                         clear_deg=[d for d in range(0, 360, 15) if d not in cases],
                         largest_first=largest, missed_at_largest_deg=misses,
                         common_rays=shared_grid(list(cases.values()))))
    return dict(schema="daedalus.rim_direction.v1", site=alias.SITE, source_sha256=pin["source_sha256"],
                rows=rows, scope="Synthetic XZ offsets every 15 degrees. Multiples of 128 through "
                "4096, 50 micrometer depth tolerance. No guarantee between offset directions.")


if __name__ == "__main__":
    print(json.dumps(report(), indent=2, allow_nan=False))
