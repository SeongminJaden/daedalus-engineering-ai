"""Extend APP residency scenarios to pinned synthetic stress sources."""
import hashlib
import json

from scripts.audit_app_stress_texture import MANIFEST_SHA, reference
from scripts.screen_app_scene_residency import measure

FILES = ("surface-128-512.glb", "surface-128-4096.glb",
         "surface-768-512.glb", "surface-768-4096.glb")


def audit():
    rows = []
    for name in FILES:
        blob = reference(name)
        rows.append(dict(name=name, sha256=hashlib.sha256(blob).hexdigest(), **measure(blob)))
    return dict(schema="daedalus.app_stress_residency.v1", manifest_sha256=MANIFEST_SHA, rows=rows,
                scope="Packed geometry plus one full-mip RGBA8 allocation per source image. "
                      "Two independent copies model source and output. No GPU allocation, "
                      "driver overhead, scratch, rendering or APP runtime was measured.")


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
