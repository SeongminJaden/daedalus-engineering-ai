"""Sample a rectangular bridge concept between the stock top and shoulder center."""
import json
import math

from core.assembly import forward_kinematics
from . import embodiment_arch_base_compliance_readiness as readiness

PARENT = ("embodiment-arch-base-compliance-readiness-v1.json",
          "8646a85f6e698caf7e4ffe5505c2d516f066fc6ffb90f1af10e36558f80b946d")
stock = readiness.registered.path.prior.height.baseline
fixed = stock.local.base.fixed


def bridge(kernel, column, shoulder, depth_mm, width_mm):
    """Build a +Y bridge in column coordinates. Dimensions and CAD positions are mm."""
    x, y, z = [1000 * a for a in shoulder]
    sec = column.genome.section
    bottom = 500 * sec.outer_height_m
    span = y - bottom
    if not all(math.isfinite(v) and v > 0 for v in (span, depth_mm, width_mm)):
        raise ValueError("Bridge dimensions must be finite and positive")
    if abs(x) > 1e-9 or abs(z) > 1e-9:
        raise ValueError("Expected the registered shoulder on the proximal X edge at Z=0")
    if depth_mm / 2 > 1000 * column.length_m or width_mm > sec.outer_width_m * 1000:
        raise ValueError("Foot extends beyond the registered stock sides")
    shape = kernel.module.Box(depth_mm, span, width_mm).translate((0, bottom + span / 2, 0))
    return shape, dict(span_mm=span, centered_foot_contact_area_mm2=depth_mm * width_mm / 2,
                       volume_mm3=depth_mm * span * width_mm)


def study(depth_mm=10., width_mm=10.):
    audit = fixed.load(*PARENT)
    source = fixed.load(*stock.SOURCE)
    kernel = stock.cad.require_kernel()
    if kernel.name != "build123d":
        raise RuntimeError("Requires build123d/OpenCascade")
    checks = []
    for route in source["rows"]:
        arm = fixed.bc._changed_forearm_length(fixed.bc.build_arm(), route["forearm_change_m"])
        arm.tool_offset_m += source["extension_local_x_m"]
        fore = arm.link("forearm")
        sec = fore.genome.section
        fore_solid = stock.cad.build_solid(fore.length_m, sec.outer_width_m, sec.outer_height_m,
                                           sec.wall_thickness_m, kernel, link_frame=True)
        for height in readiness.HEIGHTS_MM:
            col = arm.link("base_column")
            col.genome.section.outer_height_m = height / 1000
            digest = fixed.bc._digest(arm.model_dump(mode="json"))
            control, = (c for c in audit["cases"] if (c["pair_id"], c["mode"], c["height_mm"]) ==
                        (route["pair_id"], route["mode"], height))
            if control["design_sha256"] != digest:
                raise ValueError("Source design mismatch")
            shape, geometry = bridge(kernel, col, control["sites"][0]["shoulder_local_m"], depth_mm, width_mm)
            sites = []
            for entry, witness in zip(route["sites"], control["sites"], strict=True):
                q = entry["trial"]["updates"][-1]["q_after_rad"]
                if fixed.bc._digest(q) != witness["q_sha256"]:
                    raise ValueError("Endpoint joint state mismatch")
                poses = forward_kinematics(arm, q).link_transforms
                placed = stock.cad._place(shape, poses[col.name], kernel)
                forearm = stock.cad._place(fore_solid, poses[fore.name], kernel)
                sites.append(dict(site=witness["site"], q_sha256=witness["q_sha256"],
                                  source_status=entry["status"], **stock.cad.measure(placed, forearm)))
            checks.append(dict(height_mm=height, design_sha256=digest, pair_id=route["pair_id"],
                               mode=route["mode"], task_id=route["task"]["task_id"],
                               geometry=geometry, sites=sites))
    return dict(schema="daedalus.arch_shoulder_bridge.v1", sources=dict([PARENT, stock.SOURCE]),
                concept=dict(depth_x_mm=depth_mm, width_z_mm=width_mm, direction="base_column local +Y",
                             foot="Centered at X=Z=0 on top wall. Half footprint overhangs proximal edge.",
                             tip="Top-face center coincides with shoulder joint center."),
                cases=checks, scope="Illustrative rectangular solid. Span is the shortest point-to-stock "
                "distance. Cross section is caller-assumed. Mating parts, pilot, fasteners, retention, "
                "strength, base restraint, other geometry and between-endpoint motion are unassessed.")


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, allow_nan=False))
