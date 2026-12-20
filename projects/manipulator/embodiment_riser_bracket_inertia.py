"""Tool-frame mass properties of alternative uniform rectangular bracket blanks."""
import json
import math

import numpy as np

from . import embodiment_riser_bracket_adjustment as adjustment

PARENT = "embodiment-riser-bracket-adjustment-v1.json"
PARENT_SHA = "8fac3e4ef3a943a754eee00c0e824b144371f27eb68ac6b2139245d443ecaba9"
DENSITY = 2700.0
GRAVITY = 9.81


def blank(length, width, height, y, z, density=DENSITY):
    dims = np.array([length, width, height])
    if not all(math.isfinite(v) for v in (*dims, y, z, density)) or min(*dims, density) <= 0:
        raise ValueError("Expected finite centers, positive dimensions and density")
    mass = float(density * np.prod(dims))
    center = np.array([length / 2, y, z])
    center_tensor = np.diag(mass / 12 * np.array([
        width**2 + height**2, length**2 + height**2, length**2 + width**2]))
    origin_tensor = center_tensor + mass * (np.eye(3) * (center @ center) - np.outer(center, center))
    return dict(size_tool_xyz_m=dims.tolist(), center_tool_m=center.tolist(), mass_kg=mass,
                inertia_at_center_tool_axes_kg_m2=center_tensor.tolist(),
                inertia_at_tool_origin_kg_m2=origin_tensor.tolist(),
                maximum_gravity_moment_at_tool_origin_nm=float(mass * GRAVITY * np.linalg.norm(center)))


def study():
    load = adjustment.tolerance.bracket.sphere.sampled.feedback.runner.fixture.load
    source = load(PARENT, PARENT_SHA)
    tol = load(adjustment.PARENT, source["parent_sha256"])
    geom = load(adjustment.tolerance.PARENT, tol["parent_sha256"])
    nominal, = (r for r in geom["cases"] if r["name"] == "nominal")
    length = tol["nominal_length_mm"]
    error = tol["tolerances_mm"]["length"]
    low, high = source["adjustable"]["effective_travel_mm"]
    widths = geom["size_yz_m"]
    y = nominal["center_y_m"]
    cases = {name: blank(mm/1000, *widths, y, 0.) for name, mm in (
        ("manufactured_short", length-error), ("nominal", length), ("manufactured_long", length+error),
        ("short_setting_blank", length+low), ("long_setting_blank", length+high))}
    lateral = tol["tolerances_mm"]
    # The moment norm increases with length and absolute offsets for this family.
    corner = blank((length+high)/1000, *widths, abs(y)+lateral["placement_y"]/1000,
                   lateral["placement_z"]/1000)
    return dict(schema="daedalus.riser_bracket_inertia.v1", parent_sha256=PARENT_SHA,
                synthetic_material="Homogeneous aluminum-like solid, assumed density only",
                density_kg_m3=DENSITY, gravity_m_s2=GRAVITY, cases=cases,
                largest_tested_blank_at_worst_lateral_offset=corner,
                scope="Each length represents a separate uniform solid blank from tool x=0. "
                      "Setting endpoints illustrate equivalent blanks; extending an actual adjustable mechanism "
                      "does not create mass. Gravity bound is about tool origin over arbitrary orientations. "
                      "Original payload is separate. Adjustment hardware, joint strength and dynamic replay are unassessed.")


if __name__ == "__main__":
    print(json.dumps(study(), sort_keys=True, indent=2, allow_nan=False))
