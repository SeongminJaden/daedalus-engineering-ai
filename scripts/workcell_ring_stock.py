"""Compare pin stock at maximum diameter over nested registration grids."""
import json

import numpy as np

from scripts.workcell_ring_grid import OFFSETS, load

GRID = "ca2af33af248cdbff682416961fd3efbea15bc22bcf409b95558f5e9b8eee6bc"
STOCK = "3489929a0e6608ba1789743ed2e24476732a1ed83b34acb39d738f258373288a"


def screen(names, offsets, margins, candidates, reserve, plus):
    if (margins.shape != (len(names), len(offsets)) or not np.isfinite(margins).all()
            or not names or not offsets or not candidates
            or not np.isfinite([reserve, plus, *candidates]).all()
            or min(reserve, plus) < 0 or min(candidates) <= 0):
        raise ValueError("Invalid clearance screen")
    # Margins were measured at 19.2 mm OD. Diameter changes act on both sides.
    limits = 19200 + 2*(margins-reserve) - plus
    i, j = np.unravel_index(limits.argmin(), limits.shape)
    rows = []
    for nominal in candidates:
        surplus = (limits - nominal*1000)/2
        misses = surplus < 0
        rows.append(dict(nominal_mm=nominal, worst_surplus_um=float(surplus.min()),
                         failing_sites=[name for name, fail in zip(names, misses.any(axis=1)) if fail],
                         failing_pairs=int(misses.sum()), passing_offsets=int((~misses.any(axis=0)).sum())))
    return dict(max_nominal_diameter_mm=float(limits[i,j]/1000), limiting_site=names[i],
                limiting_offset_xz_um=offsets[j], candidates=rows)


def study():
    grid = load("workcell-ring-grid-v1.json", GRID)
    stock = load("workcell-web-400-pin-stock.json", STOCK)
    if (grid["pin_diameter_mm"] != 19.2 or grid["offsets_xz_um"] != list(map(list, OFFSETS))
            or grid["margin_order"] != ["export", "source"] or stock["sites"] != len(grid["placements"])
            or grid["source_sha256"] != stock["sha256"]["workcell.glb"]):
        raise ValueError("Unexpected grid or pin reference")
    names = sorted(grid["placements"])
    margins = np.array([grid["placements"][name]["margins_um"] for name in names])
    settings = []
    for width in (0, 100, 200):
        indices = [i for i, pair in enumerate(OFFSETS) if max(map(abs, pair)) <= width]
        offsets = [list(OFFSETS[i]) for i in indices]
        row = dict(per_axis_um=width, offsets=len(offsets))
        for k, key in enumerate(("export_guided", "source_export_guided")):
            base = stock["scenarios"][key]
            choices = [c["nominal_mm"] for c in base["candidates"]]
            result = screen(names, offsets, margins[:, indices, k], choices,
                            stock["radial_reserve_um"], stock["od_plus_um"])
            if width == 0 and (abs(result["max_nominal_diameter_mm"]-base["max_nominal_diameter_mm"]) > 1e-9
                               or result["limiting_site"] != base["limiting_site"]
                               or any(c["failing_sites"] != b["failing_sites"]
                                      for c, b in zip(result["candidates"], base["candidates"], strict=True))):
                raise ValueError("Centered stock screen changed")
            row[key] = result
        settings.append(row)
    return dict(schema="daedalus.ring_stock.v1", grid_sha256=GRID, stock_sha256=STOCK,
                radial_reserve_um=stock["radial_reserve_um"], od_plus_um=stock["od_plus_um"], settings=settings)


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, allow_nan=False))
