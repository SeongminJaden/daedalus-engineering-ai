"""Use an overhead workbench silhouette to distinguish repeated tray layouts."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.localize_workcell_tray import detect
from scripts.measure_roller_visibility import first_hits


def silhouette(parts, x, z, *, heights=False):
    hits = np.zeros(x.shape, dtype=bool)
    depth = np.full(x.shape, -np.inf)
    for mesh in parts:
        lo, hi = mesh.bounds
        if lo[2] <= z <= hi[2]:
            mask = (lo[0] <= x) & (x <= hi[0])
            if not heights:
                mask &= ~hits
            if mask.any():
                height, _ = first_hits([("", mesh)], 1, 1, x[mask], np.full(mask.sum(), z))
                hits[mask] |= np.isfinite(height)
                depth[mask] = np.maximum(depth[mask], height)
    return depth if heights else hits


def match(positions, offsets, observed, left, right, pitch):
    candidates = []
    for i, pos in enumerate(positions):
        x = pos[0] + offsets
        visible = (left < x) & (x < right)
        # Ignore rays within half a pixel of either predicted edge.
        interior = np.minimum(abs(left-x), abs(right-x)) > pitch/2
        if not np.any((visible != observed) & interior):
            candidates.append(i)
    return candidates


def fit_height_cutoffs(positions, offsets, measured, left, right, pitch):
    """Find each candidate's open threshold interval from its two pixel classes."""
    fits = []
    for i, pos in enumerate(positions):
        x = pos[0] + offsets
        inside = (x > left + pitch/2) & (x < right - pitch/2)
        outside = (x < left - pitch/2) | (x > right + pitch/2)
        if not (inside.any() and outside.any()):
            raise ValueError("Both sides of the predicted edge must be observed")
        lower, upper = float(measured[outside].max()), float(measured[inside].min())
        fits.append(dict(tray=i, max_background_m=lower, min_foreground_m=upper,
                         separation_mm=1000*(upper-lower)))
    return fits


def occlusion_bounds(positions, offsets, observed, left, right, pitch, true_tray):
    """Shortest contiguous missing run admitting each otherwise excluded identity."""
    alternatives = []
    for i, pos in enumerate(positions):
        if i == true_tray:
            continue
        x = pos[0] + offsets
        usable = np.minimum(abs(x-left), abs(x-right)) > pitch/2
        differences = np.flatnonzero(usable & (((left < x) & (x < right)) != observed))
        if not len(differences):
            raise ValueError("Ambiguous unmasked control")
        start, end = int(differences[0]), int(differences[-1])
        visible = np.ones(len(offsets), dtype=bool)
        visible[start:end+1] = False
        replayed = match(positions, offsets[visible], observed[visible], left, right, pitch)
        if i not in replayed or true_tray not in replayed:
            raise ValueError("Missing-strip witness did not reproduce the ambiguity")
        alternatives.append(dict(alternative=i, contradictions=len(differences), first_ray=start,
                                 last_ray=end, strip_rays=end-start+1, surviving_trays=replayed))
    return alternatives


def foreground_strips(positions, offsets, observed, left, right, pitch, true_tray, *, return_votes=False):
    """Enumerate every contiguous foreground strip using prefix mismatch counts."""
    starts, ends = np.triu_indices(len(offsets))
    scores = []
    for pos in positions:
        x = pos[0] + offsets
        inside = (left < x) & (x < right)
        valid = np.minimum(abs(x-left), abs(right-x)) > pitch/2
        before = valid & (observed != inside)
        after = valid & ~inside
        diff = np.r_[0, np.cumsum(after.astype(int)-before.astype(int))]
        scores.append(before.sum() + diff[ends+1] - diff[starts])
    fits = np.array(scores) == 0
    count = fits.sum(axis=0)
    if return_votes:
        return np.where(count == 1, fits.argmax(axis=0), -1)
    wrong = (count == 1) & ~fits[true_tray]
    witness = None
    if np.any(wrong):
        candidates = np.flatnonzero(wrong)
        k = candidates[np.argmin((ends-starts)[candidates])]
        a, b = int(starts[k]), int(ends[k])
        modified = observed.copy()
        modified[a:b+1] = True
        ids = match(positions, offsets, modified, left, right, pitch)
        if len(ids) != 1 or ids[0] == true_tray:
            raise ValueError("False identity witness failed direct replay")
        witness = dict(first_ray=a, last_ray=b, rays=b-a+1, assigned=ids[0])
    return dict(strips=len(starts), unique_correct=int(((count == 1) & fits[true_tray]).sum()),
                unique_wrong=int(wrong.sum()), ambiguous=int((count > 1).sum()),
                rejected=int((count == 0).sum()), shortest_wrong=witness)


def scanline_votes(parts, positions, offsets, camera, left, right, pitch, true_tray):
    clean, corrupted = [], []
    for dz in (-.040, 0., .040):
        height = silhouette(parts, camera[0]+offsets, camera[1]+dz, heights=True)
        observed = np.maximum(height, .700) > .720
        ids = match(positions, offsets, observed, left, right, pitch)
        if ids != [true_tray]:
            raise ValueError("Clean scanline failed its identity control")
        clean.append(ids[0])
        corrupted.append(foreground_strips(positions, offsets, observed, left, right, pitch,
                                           true_tray, return_votes=True))
    counts = []
    # One axis-aligned rectangle presents the same X interval to every
    # line it covers. Enumerate every possible contiguous set of lines.
    for first in range(3):
        for last in range(first, 3):
            votes = np.stack([v if first <= n <= last else np.full_like(v, clean[n])
                              for n, v in enumerate(corrupted)])
            accepted = np.stack([(votes == i).sum(axis=0) >= 2 for i in range(4)])
            counts.append(dict(first_line=first, last_line=last, trials=votes.shape[1],
                               correct=int(accepted[true_tray].sum()),
                               wrong=int(accepted.sum()-accepted[true_tray].sum()),
                               abstain=int((~accepted.any(axis=0)).sum())))
    return counts


def replay(geometry, evidence, *, background=False, infer_cutoff=False, occlusion=False, foreground=False, multiline=False):
    hashes = json.loads((evidence / "workcell-web-400-ring-alignment.json").read_text())["sha256"]
    centers = np.array([[x, -.62] for x in (.06, .33, .60, .87)])
    pitch = .005
    offsets = (np.arange(260) + .5 - 130)*pitch
    # Nominal bench width and center from prepare_complex_workcell.workcell.
    left, right = .58 - 1.32/2, .58 + 1.32/2
    rows = []
    for name in ("workcell.glb", "decoded.glb"):
        path = geometry/name
        if hashlib.sha256(path.read_bytes()).hexdigest() != hashes[name]:
            raise ValueError("Expected frozen job 400 input")
        parts = trimesh.load_scene(path, process=False).dump()
        for index, center in enumerate(centers):
            camera = center + np.array([.0073, -.0057])
            local = detect(parts, camera).mean(axis=0)
            positions = centers - local
            if multiline:
                rows.append(dict(mesh=name, true_tray=index, votes=scanline_votes(
                    parts, positions, offsets, camera, left, right, pitch, index)))
                continue
            if foreground:
                depth = silhouette(parts, camera[0]+offsets, camera[1], heights=True)
                observed = np.maximum(depth, .700) > .720
                rows.append(dict(mesh=name, true_tray=index, **foreground_strips(
                    positions, offsets, observed, left, right, pitch, index)))
                continue
            if occlusion:
                depth = silhouette(parts, camera[0]+offsets, camera[1], heights=True)
                observed = np.maximum(depth, .700) > .720
                trials = occlusion_bounds(positions, offsets, observed, left, right, pitch, index)
                rows.append(dict(mesh=name, true_tray=index, alternatives=trials,
                                 shortest_ambiguous_strip_rays=min(t["strip_rays"] for t in trials)))
                continue
            if infer_cutoff:
                depth = silhouette(parts, camera[0]+offsets, camera[1], heights=True)
                for plane in (.700, .739, .740):
                    measured = np.maximum(depth, plane)
                    fits = fit_height_cutoffs(positions, offsets, measured, left, right, pitch)
                    # Opposite signed errors can shrink a gap by twice the per-ray bound.
                    robust_ids = {str(error): [f["tray"] for f in fits if f["separation_mm"] > 2*error]
                                  for error in (.001, .25, .49)}
                    biased = fit_height_cutoffs(positions, offsets, measured+.021, left, right, pitch)
                    if any(abs(a["separation_mm"]-b["separation_mm"]) > 1e-9 for a,b in zip(fits,biased)):
                        raise ValueError("Common height bias changed a separation")
                    rows.append(dict(mesh=name, true_tray=index, simulated_plane_m=plane,
                                     fits=fits, candidates_by_per_ray_error_mm=robust_ids))
                continue
            if background:
                depth = silhouette(parts, camera[0]+offsets, camera[1], heights=True)
                for height in (0., .700):
                    # An infinite, horizontal background is visible on every miss.
                    with_plane = np.maximum(depth, height)
                    threshold = (height+.740)/2
                    valid = np.isfinite(with_plane)
                    mask = with_plane > threshold
                    rows.append(dict(mesh=name, true_tray=index, background_m=height,
                        cutoff_m=threshold, valid_rays=int(valid.sum()),
                        raw_validity_candidates=match(positions, offsets, valid, left, right, pitch),
                        height_candidates=match(positions, offsets, mask, left, right, pitch),
                        bias_replay=[dict(bias_mm=bias, candidates=match(positions, offsets,
                            with_plane + bias/1000 > threshold, left, right, pitch))
                            for bias in (-21, -19, 19, 21)] if height == .700 else [],
                        classification_margin_mm=1000*float(np.min(abs(with_plane-threshold)))))
                continue
            observed = silhouette(parts, camera[0]+offsets, camera[1])
            for width in (.210, .800, 1.300):
                crop = abs(offsets) < width/2
                candidates = match(positions, offsets[crop], observed[crop], left, right, pitch)
                rows.append(dict(mesh=name, true_tray=index, width_mm=round(width*1000),
                                 occupied_rays=int(observed[crop].sum()), rays=int(crop.sum()),
                                 surviving_trays=candidates))
    return dict(job=400, mesh_sha256=hashes, motion_xz_mm=[7.3,-5.7], pitch_mm=5, rows=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("geometry", type=Path)
    parser.add_argument("evidence", type=Path)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--multiline", action="store_true", help="Replay foreground rectangles with a two-of-three scanline vote")
    modes.add_argument("--foreground", action="store_true", help="Replay every opaque foreground strip on the wide scanline")
    modes.add_argument("--occlusion", action="store_true", help="Bound identity ambiguity from a single missing scanline strip")
    modes.add_argument("--infer-cutoff", action="store_true", help="Fit an unknown separating height for each camera hypothesis")
    modes.add_argument("--background", action="store_true", help="Compare validity and height segmentation against two background planes")
    args = parser.parse_args()
    print(json.dumps(replay(args.geometry, args.evidence, background=args.background, infer_cutoff=args.infer_cutoff, occlusion=args.occlusion, foreground=args.foreground, multiline=args.multiline), indent=2, allow_nan=False))
