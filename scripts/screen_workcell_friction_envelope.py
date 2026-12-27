"""Intersect a static workcell support envelope with a declared Coulomb friction bound."""
import argparse
import json
import math
from pathlib import Path

from scripts import screen_workcell_bushing_support as support

G = 9.80665


def intersect(interval, mu):
    """Nonnegative acceleration with no fastening and isotropic static friction."""
    if isinstance(mu, bool) or not isinstance(mu, (int, float)) or not math.isfinite(mu) or mu < 0:
        raise ValueError("Expected a finite nonnegative friction coefficient")
    if interval is None:
        return None
    lo = interval["min_m_s2"]
    tip = interval["max_m_s2"]
    slide = mu * G
    if not math.isfinite(slide):
        raise ValueError("Friction bound overflow")
    hi = min(tip, slide) if tip is not None else slide
    if hi < lo:
        return None
    return dict(min_m_s2=lo, max_m_s2=hi,
                upper_limit="both" if tip == slide else "tipping" if tip is not None and tip < slide else "sliding")


def compare(candidate, direction, mu):
    # Validate before loading geometry.
    intersect(None, mu)
    if support.acceleration_direction(direction) is None:
        raise ValueError("A horizontal direction is required")
    result = support.compare(candidate, direction_xz=direction)
    return dict(schema="daedalus.workcell_friction_envelope.v1",
                source_sha256=result["source_sha256"], candidate_sha256=result["candidate_sha256"],
                direction_xz=result["acceleration_direction_xz"], friction_coefficient=mu,
                gravity_m_s2=G, tipping={k: result[k]["acceleration_interval_m_s2"] for k in ("source", "candidate")},
                combined={k: intersect(result[k]["acceleration_interval_m_s2"], mu) for k in ("source", "candidate")},
                service_result_verified=False,
                scope="Quasi-static rigid body, horizontal support, isotropic Coulomb friction, "
                      "uniform density and no fastening. Pressure, transients and real friction are unverified.")


def controls():
    return dict(schema="daedalus.workcell_friction_controls.v1", synthetic=True,
                cases={name: compare(blob, direction, mu) for name, blob, direction, mu in (
                    ("identity", support.source_bytes(support.SOURCE), [1, 0], .6),
                    ("edge_tipping", support.shifted([-.04, 0, 0]), [1, 0], .6),
                    ("edge_sliding", support.shifted([-.04, 0, 0]), [1, 0], .4),
                    ("overhang", support.shifted([-.06, 0, 0]), [1, 0], .6))})


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--controls", action="store_true")
    g.add_argument("--candidate", type=Path)
    p.add_argument("--direction-xz", type=float, nargs=2)
    p.add_argument("--mu", type=float)
    a = p.parse_args()
    if a.controls and (a.direction_xz is not None or a.mu is not None):
        p.error("Controls do not accept additional parameters")
    if a.candidate and (a.direction_xz is None or a.mu is None):
        p.error("Candidate requires direction and friction coefficient")
    if a.candidate and a.candidate.stat().st_size > 256*1024*1024:
        p.error("Candidate exceeds size limit")
    result = controls() if a.controls else compare(a.candidate.read_bytes(), a.direction_xz, a.mu)
    print(json.dumps(result, indent=2, allow_nan=False))
