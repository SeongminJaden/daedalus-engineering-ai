"""Reproduce local multi-scale texture controls for two pinned synthetic surfaces."""
import json

from scripts.audit_app_stress_texture import reference
from scripts.audit_app_texture_pyramid import compare


def audit():
    small = reference("surface-128-512.glb")
    large = reference("surface-128-4096.glb")
    return dict(schema="daedalus.app_texture_pyramid_controls.v1",
                identity=compare("stress-base", small),
                lower_resolution_surface=compare("stress-texture", small),
                scope="Synthetic cross-source comparison. The smaller fixture is not a returned "
                      "APP result or a controlled resampling of the larger fixture.")


if __name__ == "__main__":
    print(json.dumps(audit(), sort_keys=True, indent=2, allow_nan=False))
