"""Check POSITION bounds metadata on a synthetic instanced workcell."""
import copy
import hashlib
import json

import numpy as np

from scripts import compact_web_animation_keys as compact
from scripts import prepare_web_textured_bank as bank
from scripts import screen_web_bushing_instances as instances
from scripts.prepare_animated_slide import encode, parse

NAME = bank.bank.NAMES[1]


def check(positions, low, high, tolerance=1e-7):
    p, low, high = (np.asarray(x, dtype=float) for x in (positions, low, high))
    if (p.ndim != 2 or p.shape[1] != 3 or not len(p) or low.shape != (3,) or high.shape != (3,)
            or not all(np.isfinite(x).all() for x in (p, low, high)) or np.any(low > high)
            or not np.isfinite(tolerance) or tolerance < 0):
        raise ValueError("Invalid positions or bounds")
    excess = np.maximum(np.maximum(low-p, p-high), 0)
    actual_low, actual_high = p.min(axis=0), p.max(axis=0)
    return dict(outside_vertices=int(np.any(excess > tolerance, axis=1).sum()),
                max_excess_mm=float(excess.max()*1000),
                max_bound_error_mm=float(max(np.abs(actual_low-low).max(), np.abs(actual_high-high).max())*1000))


def overlap(low, high, view_low, view_high):
    return bool(np.all(np.asarray(high) >= view_low) and np.all(np.asarray(low) <= view_high))


def audit():
    source, _ = bank.bank.choose.export.candidate()
    base = compact.compact(bank.build(bank.bank.build(source, 12)))
    base, _ = instances.instance(base)
    doc, data = parse(base)
    node, = [n for n in doc["nodes"] if n.get("name") == NAME]
    mesh = copy.deepcopy(doc["meshes"][node["mesh"]])
    primitive, = mesh["primitives"]
    index = primitive["attributes"]["POSITION"]
    positions = bank.accessor(doc, data, index, 5126, "VEC3", 3, "<f4").astype(float)
    original = doc["accessors"][index]
    low, high = np.array(original["min"]), np.array(original["max"])
    valid = check(positions, low, high)
    # Clone metadata only, retaining the original binary buffer and other instances.
    stale = copy.deepcopy(original)
    shift = np.array([max(1., float(high[0]-low[0])*4), 0., 0.])
    stale["min"], stale["max"] = (low+shift).tolist(), (high+shift).tolist()
    primitive["attributes"]["POSITION"] = len(doc["accessors"])
    doc["accessors"].append(stale)
    node["mesh"] = len(doc["meshes"])
    doc["meshes"].append(mesh)
    control = encode(doc, data)
    invalid = check(positions, stale["min"], stale["max"])
    pad = np.full(3, .01)
    return dict(schema="daedalus.web_accessor_bounds.v1", node=NAME,
                source_sha256=hashlib.sha256(base).hexdigest(),
                stale_sha256=hashlib.sha256(control).hexdigest(),
                source=valid, stale=invalid,
                source_overlaps_local_view=overlap(low, high, low-pad, high+pad),
                stale_overlaps_local_view=overlap(low+shift, high+shift, low-pad, high+pad),
                scope="Only POSITION accessor bounds metadata changes. A local axis-aligned view "
                      "illustrates a possible false cull. Actual renderer culling and WEB behavior "
                      "are unmeasured.")


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
