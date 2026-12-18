"""Predict each pin command from other visual centres using a known rigid fixture pattern."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from scripts.workcell_bore_contacts import ROOT, ROSTER, bushing_name, load, planes, summarize


def rigid(source, measured):
    """Least squares planar rotation and translation, with row-vector coordinates."""
    if source.shape != measured.shape or not np.isfinite([source, measured]).all():
        raise ValueError("Invalid centre pairs")
    a, b = source.mean(axis=0), measured.mean(axis=0)
    u, s, vt = np.linalg.svd((source-a).T @ (measured-b))
    if s[-1] < 1e-12 or np.linalg.det(u @ vt) <= 0:
        raise ValueError("Degenerate or reflected fixture")
    rotation = u @ vt
    return rotation, b - a @ rotation


def predict(nominal, observed, groups):
    if len(groups) != len(nominal) or observed.shape != nominal.shape:
        raise ValueError("Unmatched station roster")
    commands = np.empty_like(nominal, dtype=float)
    for i, group in enumerate(groups):
        keep = (groups == group) & (np.arange(len(groups)) != i)
        rotation, shift = rigid(nominal[keep], observed[keep])
        commands[i] = nominal[i] @ rotation + shift
    return commands


def evaluate(keys, nominal, observed, truth, groups, axes, normals, support):
    methods = {}
    for label, commands in (("visual", observed), ("other_35", predict(nominal, observed, np.zeros(len(keys)))),
                            ("tray_other_8", predict(nominal, observed, groups))):
        error = np.linalg.norm(commands-truth, axis=1)*1e6
        gaps = ((support - (commands-axes) @ normals.T).min(axis=1) - .00998)*1e6
        methods[label] = dict(rms_error_um=float(np.sqrt(np.mean(error**2))), worst_error_um=float(max(error)),
                              cleared=int(sum(gaps>0)), min_gap_um=float(min(gaps)),
                              tray_counts=[int(sum(gaps[groups==g]>0)) for g in sorted(set(groups))],
                              gap_um=dict(zip(keys,gaps.tolist())))
    return methods


def inputs(visual, *, candidate=False):
    ref = json.loads((ROOT/"workcell-bushing-collision-v1.json").read_bytes())
    raw = (ROOT/"complex-workcell-001.glb").read_bytes()
    layer = (ROOT/"workcell-bushing-collision-v1.glb").read_bytes()
    digest = sha256(visual).hexdigest()
    if (sha256(raw).hexdigest() != ref["source_sha256"] or sha256(layer).hexdigest() != ref["collision_sha256"]
            or (digest != ref["visual_sha256"] and not candidate)):
        raise ValueError("Unexpected workcell digest")
    original, scene, collision = map(load, (raw, visual, layer))
    keys = sorted(ROSTER)
    centers = {n:original.geometry[n].bounds.mean(axis=0) for n in keys}
    summarize(scene, centers)
    boxes = {bushing_name(m):m.bounds.mean(axis=0) for m in scene.dump()}
    nominal = np.array([centers[n][[0, 2]] for n in keys])
    observed = np.array([boxes[n][[0, 2]] for n in keys])
    groups = np.array([n.split("-")[1] for n in keys])
    origin, normals, support = planes(next(iter(collision.geometry.values())))
    axes = np.array([origin + collision.graph[n][0][[0, 2], 3] for n in keys])
    return ref, digest, keys, nominal, observed, groups, axes, normals, support


def study(visual, *, candidate=False):
    ref, digest, keys, nominal, observed, groups, axes, normals, support = inputs(visual, candidate=candidate)
    methods = evaluate(keys, nominal, observed, nominal, groups, axes, normals, support)
    # A separate ideal sensor control moves tray 3 and its actual bores by +100 µm.
    shift = np.zeros_like(nominal)
    shift[groups == "3", 0] = .0001
    moved = evaluate(keys, nominal, nominal+shift, nominal+shift, groups, axes+shift, normals, support)
    return dict(schema="daedalus.workcell_axis_registration.v1", visual_sha256=digest,
                collision_sha256=ref["collision_sha256"], source_sha256=ref["source_sha256"],
                matches_web_400=digest == ref["visual_sha256"], diameter_mm=19.96, methods=methods,
                synthetic_perfect_centers_tray_3_shift_x_um_100=moved,
                scope="Known fixture coordinates, registered node identities and parallel axes. "
                      "Each fitted command excludes its own observed box centre. No camera noise or dynamics.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("visual", type=Path)
    parser.add_argument("--candidate", action="store_true")
    args = parser.parse_args()
    print(json.dumps(study(args.visual.read_bytes(), candidate=args.candidate), indent=2, allow_nan=False))
