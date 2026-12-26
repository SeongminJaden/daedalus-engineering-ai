"""Measure fixed gauge clearances after synthetic bushing instancing."""
import hashlib
import json

import numpy as np
import trimesh

from scripts import audit_web_bushing_bore as bore
from scripts import audit_web_scene_raster as scene
from scripts import compact_web_animation_keys as compact
from scripts import prepare_web_textured_bank as bank
from scripts import screen_web_bushing_instances as instances


def compare(base, candidate):
    a, b = scene.scene_parts(base), scene.scene_parts(candidate)
    if a.keys() != b.keys():
        raise ValueError("Scene roster changed")
    rows = []
    for name in bank.bank.NAMES[:12]:
        va, fa = a[name]
        vb, fb = b[name]
        if not np.array_equal(fa, fb):
            raise ValueError("Bushing topology changed")
        center = (va.min(axis=0)+va.max(axis=0))/2
        ref = bore.sample(trimesh.Trimesh(va, fa, process=False), center)
        out = bore.sample(trimesh.Trimesh(vb, fb, process=False), center)
        if any(x is None or y is None for x,y in zip(ref, out, strict=True)):
            rows.append(dict(node=name, status="unresolved", samples=None))
            continue
        x, y = np.asarray(ref), np.asarray(out)
        rows.append(dict(node=name, status="measured", samples=len(x),
                         source_min_clearance_mm=float((x-bore.GAUGE_RADIUS_MM).min()),
                         candidate_min_clearance_mm=float((y-bore.GAUGE_RADIUS_MM).min()),
                         max_radial_error_um=float(np.abs(x-y).max()*1000)))
    return rows


def audit():
    source, manifest = bank.bank.choose.export.candidate()
    base = compact.compact(bank.build(bank.bank.build(source, 12)))
    candidate, _ = instances.instance(base)
    return dict(schema="daedalus.web_instance_bores.v1", source_sha256=manifest["glb_sha256"],
                base_sha256=hashlib.sha256(base).hexdigest(),
                candidate_sha256=hashlib.sha256(candidate).hexdigest(),
                gauge_radius_mm=bore.GAUGE_RADIUS_MM, depths_m=list(bore.DEPTH_OFFSETS_M),
                rows=compare(base, candidate),
                scope="Fixed source-centred radial rays against each synthetic bushing surface. "
                      "Three depths and sixteen angles do not certify continuous clearance, "
                      "solid containment, or WEB processing.")


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
