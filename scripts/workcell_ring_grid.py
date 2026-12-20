"""Check 16-site guidance across every bushing and shared probe offset."""
import argparse
from hashlib import sha256
from itertools import product
import json
from pathlib import Path

import numpy as np

from scripts.compare_bushing_context import first_hits, guided_margin_um
from scripts.workcell_ring_registration import GRID_UM, ROOT, load
from scripts.workcell_orientation_signals import SOURCE, EXPORT, bushings

CENTER = "ff1d9daac3ff1800f5530ee8beacb6be42126421373bcbed8457bce5372db720"
TRANSFER = "a6b179db94c77de88e5eda3451dc923acbab8ffb2b9131459cc74d0b14ad7c68"
OFFSETS = list(product(GRID_UM, repeat=2))
ZERO = OFFSETS.index((0, 0))


def directions(candidate, pivot):
    theta = 2*np.pi*(np.arange(16)+.5)/16
    unit = np.stack((np.cos(theta), np.sin(theta)), axis=1)
    centers = pivot[[0, 2]] + np.array(OFFSETS)*1e-6
    rays = centers[:, None, :] + .015*unit
    h, _ = first_hits([("bushing", candidate)], 1, 1, rays[..., 0], rays[..., 1])
    if not np.isfinite(h).all():
        raise ValueError("Incomplete inspection ring")
    # Orthogonal sine and cosine columns on a complete uniform ring.
    return (h-h.mean(axis=1, keepdims=True)) @ unit / (8*.015)


def measure(original, candidate):
    pivot = original.bounds.mean(axis=0)
    pivot[1] = .787
    slopes = directions(candidate, pivot)
    return np.array([[guided_margin_um(part, pivot, slope, 9.6) for part in (candidate, original)]
                     for slope in slopes])


def summarize(margins):
    if margins.shape != (len(OFFSETS), 2) or not np.isfinite(margins).all():
        raise ValueError("Incomplete margin grid")
    clear = margins > 0
    return dict(center_um=margins[ZERO].tolist(), minimum_um=margins.min(axis=0).tolist(),
                worst_offset_xz_um=[OFFSETS[i] for i in margins.argmin(axis=0)],
                blocked=(~clear).sum(axis=0).tolist(), changed=(clear != clear[ZERO]).sum(axis=0).tolist(),
                margins_um=margins.tolist())


def study(path):
    original = ROOT / "complex-workcell-001.glb"
    if sha256(original.read_bytes()).hexdigest() != SOURCE or sha256(path.read_bytes()).hexdigest() != EXPORT:
        raise ValueError("Expected WEB 400 pair")
    centered = load("workcell-web-400-ring-alignment.json", CENTER)
    transfer = load("workcell-ring-transfer-v1.json", TRANSFER)
    reference = {r["name"]: r["export"] for r in centered["bushings"]}
    source, export = bushings(original), bushings(path)
    if set(source) != set(export) or set(source) != set(reference) or len(source) != 36:
        raise ValueError("Unexpected placements")
    rows = {}
    for name, part in sorted(source.items()):
        values = measure(part, export[name])
        baseline = [reference[name][f] for f in ("guided_margin_um", "guided_margin_on_source_um")]
        if not np.allclose(values[ZERO], baseline, rtol=0, atol=1e-6):
            raise ValueError("Centered baseline drift")
        if name == transfer["placement"]:
            prior = {tuple(r["offset_xz_um"]): r["margins_um"]["ring16_phase0"] for r in transfer["rows"]}
            if not np.allclose(values, [prior[k] for k in OFFSETS], rtol=0, atol=1e-6):
                raise ValueError("Transfer baseline drift")
        rows[name] = summarize(values)
    blocked = (np.array([r["margins_um"] for r in rows.values()]) <= 0).sum(axis=0)
    return dict(schema="daedalus.ring_grid.v1", source_sha256=SOURCE, export_sha256=EXPORT,
                center_sha256=CENTER, transfer_sha256=TRANSFER, pin_diameter_mm=19.2, ring_radius_mm=15,
                ring_sites=16, offsets_xz_um=OFFSETS, margin_order=["export", "source"],
                blocked_by_offset=blocked.tolist(), placements=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("export", type=Path)
    print(json.dumps(study(parser.parse_args().export), indent=2, allow_nan=False))
