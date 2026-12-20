"""Bracket separator width under a continuous bounded rotation and translation."""
import argparse
from hashlib import sha256
import json
from math import cos, radians, sin
from pathlib import Path

from scripts.workcell_jacket_angle import DATA, HALF, X, Z, study as rotation

ANGLE_SHA = "9798a84b8cea60ecacaaabe255a2e575c091bb134b89d3f69ad81d1c5d0d9046"
DOMAIN = (-50., 0.)
BASE = -27.


def forbidden(hit, width_um):
    """Open command interval keeping this cable point strictly inside the blade."""
    angle = radians(hit["rotation_deg"])
    c,s = cos(angle),sin(angle)
    u = hit["local_x_mm"]
    x,z = hit["surface_xz_mm"]
    if not (0 < width_um <= 2540 and abs(u) < HALF and abs(hit["rotation_deg"]) <= .1
            and abs(hit["center_error_mm"]) <= .002 and abs(hit["lateral_error_mm"]) <= .010):
        raise ValueError("Invalid blade or witness")
    center = hit["blade_offset_mm"] + hit["center_error_mm"]
    radius = (width_um+4)/2000
    limits = []
    for v in (center+radius,center-radius):
        dx = x-X-u*c+v*s
        if abs(dx) > 1:
            return None
        limits.append(BASE+1000*(z-Z-hit["lateral_error_mm"]-u*s-v*c))
    return dict(cable=hit["cable"],open_interval_um=limits)


def covers(intervals, domain=DOMAIN):
    """Tangency between two open intervals leaves a possible command."""
    end = domain[0]
    for lo,hi in sorted(intervals):
        if lo < end:
            end = max(end,hi)
    return end > domain[1]


def compare(rows, width_um):
    if not 0 < width_um <= 2540:
        raise ValueError("Only narrowing preserves the original enclosure")
    # The original angular displacement bound also encloses every narrower blade.
    clearance = min(r["lower_bound_mm"] for r in rows)*1000 + (2540-width_um)/2
    exclusions = [dict(interval,mesh=mesh) for mesh,row in zip(("source","comparison"),rows,strict=True)
                  for h in row["hits"]
                  if (interval := forbidden(h,width_um)) is not None]
    impossible = covers([e["open_interval_um"] for e in exclusions])
    if clearance > 0 and impossible:
        raise ValueError("Inconsistent rotation bounds")
    return dict(width_um=width_um,base_margin_lower_um=clearance,exclusions=exclusions,
                status="clear_at_base" if clearance > 0 else "excluded_in_domain" if impossible else "unresolved")


def study(candidate=None):
    raw = (DATA/"workcell-jacket-angle-v1.json").read_bytes()
    if sha256(raw).hexdigest() != ANGLE_SHA:
        raise ValueError("Changed angular control")
    archive = json.loads(raw) if candidate is None else rotation(candidate)
    key = "export" if candidate is None else "candidate"
    source,other = (archive[k] for k in ("source",key))
    rows = [next(r for r in mesh["rows"] if r["bound_deg"] == .1) for mesh in (source,other)]
    return dict(schema="daedalus.jacket_redesign.v1",reference_sha256=ANGLE_SHA,
                rotation_controls=rows,
                comparison=key,source_sha256=source["sha256"],comparison_sha256=other["sha256"],
                command_domain_um=DOMAIN,base_command_um=BASE,rotation_bound_deg=.1,
                scope="Continuous shifts relative to 76 mm. Both meshes must clear. Each open exclusion "
                      "uses a separate allowed axial shift and error realization. Full width error +/-4 um.",
                rows=[compare(rows,w) for w in (2540,2536,2535,2530)])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate",type=Path)
    print(json.dumps(study(parser.parse_args().candidate),indent=2,allow_nan=False))
