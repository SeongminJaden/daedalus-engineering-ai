"""Check every registered link blank against the archived shoulder bridge at route endpoints."""
import json
from collections import Counter

from core.assembly import forward_kinematics
from . import embodiment_arch_shoulder_bridge as prior

BRIDGE = ("embodiment-arch-shoulder-bridge-v1.json",
          "6e91a45c08870e8feb2c011d605c8771c610336c9e5dcfbf778abad2a8740ff1")


def study():
    parent = prior.fixed.load(*BRIDGE)
    source = prior.fixed.load(*prior.stock.SOURCE)
    kernel = prior.stock.cad.require_kernel()
    if kernel.name != "build123d":
        raise RuntimeError("Requires OpenCascade via build123d")
    rows = []
    tally = Counter()
    for control in parent["cases"]:
        route, = (r for r in source["rows"] if (r["pair_id"], r["mode"], r["task"]["task_id"]) ==
                  (control["pair_id"], control["mode"], control["task_id"]))
        arm = prior.fixed.bc._changed_forearm_length(prior.fixed.bc.build_arm(), route["forearm_change_m"])
        arm.tool_offset_m += source["extension_local_x_m"]
        column = arm.link("base_column")
        column.genome.section.outer_height_m = control["height_mm"] / 1000
        if prior.fixed.bc._digest(arm.model_dump(mode="json")) != control["design_sha256"]:
            raise ValueError("Design differs from bridge archive")
        solids = {}
        for link in arm.links:
            section = link.genome.section
            solids[link.name] = prior.stock.cad.build_solid(link.length_m, section.outer_width_m,
                section.outer_height_m, section.wall_thickness_m, kernel, link_frame=True)
        for entry, baseline in zip(route["sites"], control["sites"], strict=True):
            q = entry["trial"]["updates"][-1]["q_after_rad"]
            if prior.fixed.bc._digest(q) != baseline["q_sha256"]:
                raise ValueError("Route pose mismatch")
            local = prior.readiness.shoulder_geometry(arm, q)["shoulder_local_m"]
            shape, geometry = prior.bridge(kernel, column, local,
                parent["concept"]["depth_x_mm"], parent["concept"]["width_z_mm"])
            if abs(geometry["span_mm"] - control["geometry"]["span_mm"]) > 1e-8:
                raise ValueError("Bridge span mismatch")
            poses = forward_kinematics(arm, q).link_transforms
            bridge = prior.stock.cad._place(shape, poses[column.name], kernel)
            links = {}
            for name, solid in solids.items():
                placed = prior.stock.cad._place(solid, poses[name], kernel)
                measurement = prior.stock.cad.measure(bridge, placed)
                if name == "forearm" and any(baseline[k] != v for k, v in measurement.items()):
                    raise ValueError("Prior forearm control differs")
                links[name] = measurement
                tally[measurement["status"]] += 1
            rows.append(dict(pair_id=control["pair_id"], mode=control["mode"], task_id=control["task_id"],
                             height_mm=control["height_mm"], design_sha256=control["design_sha256"],
                             site=baseline["site"], q_sha256=baseline["q_sha256"],
                             source_status=baseline["source_status"], links=links))
    return dict(schema="daedalus.arch_shoulder_bridge_links.v1", sources=dict([BRIDGE,prior.stock.SOURCE]),
                rows=rows, counts=dict(tally), intended_contact="base_column top wall",
                scope="Six hollow link blanks. Joint axes and TCP are frames without separate solids. "
                      "Ground, pedestal, mounts, fasteners, housings, tool, cables, swept motion and physical fit unassessed.")


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, allow_nan=False))
