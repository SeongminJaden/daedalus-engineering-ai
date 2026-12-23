"""Endpoint CAD screen for symmetric shoulder stanchions and a full upper crossbar."""
import json
from collections import Counter
from itertools import product

from core.assembly import forward_kinematics
from . import embodiment_arch_shoulder_offset as offset_study

SOURCE = ("embodiment-arch-shoulder-bridge-links-v1.json",
          "75838a94c2b28d3b4835eeff7b788fc6d6090227c18b4e2ea5b284221e22a201")
OFFSETS_MM = (30, 50, 70)
SECTIONS_MM = (6, 10)
prior = offset_study.prior
OFFSET_CONTROL = ("embodiment-arch-shoulder-offset-v1.json",
                  "9752602f596cbe84cc1f55fb2228471bc448aaa94d4d8ff80c7cc2222dcd3e88")


def concept(kernel, bottom, top, offset, section):
    """Union two mirrored L uprights at their shared foot and join their top returns."""
    if offset <= 0:
        raise ValueError("Specify positive centerline half-spacing")
    left = offset_study.concept(kernel, bottom, top, -offset, section)
    right = offset_study.concept(kernel, bottom, top, offset, section)
    shape = left.fuse(right)
    if len(shape.solids()) != 1 or not shape.is_valid:
        raise ValueError("Paired stanchions must form one valid solid")
    return shape


def study():
    source = prior.fixed.load(*prior.stock.SOURCE)
    baseline = prior.fixed.load(*SOURCE)
    previous = prior.fixed.load(*OFFSET_CONTROL)
    catalog = {}
    cases = []
    kernel = prior.stock.cad.require_kernel()
    if kernel.name != "build123d":
        raise RuntimeError("Requires build123d/OpenCascade")
    for row in baseline["rows"]:
        route, = (r for r in source["rows"] if (r["pair_id"], r["mode"], r["task"]["task_id"])
                  == (row["pair_id"], row["mode"], row["task_id"]))
        q = route["sites"][row["site"]]["trial"]["updates"][-1]["q_after_rad"]
        if prior.fixed.bc._digest(q) != row["q_sha256"]:
            raise ValueError("Archive pose mismatch")
        height = row["height_mm"]
        design = row["design_sha256"]
        if design not in catalog:
            arm = prior.fixed.bc._changed_forearm_length(prior.fixed.bc.build_arm(), route["forearm_change_m"])
            arm.tool_offset_m += source["extension_local_x_m"]
            arm.link("base_column").genome.section.outer_height_m = height / 1000
            if prior.fixed.bc._digest(arm.model_dump(mode="json")) != design:
                raise ValueError("Archive design mismatch")
            solids = {}
            for link in arm.links:
                sec = link.genome.section
                solids[link.name] = prior.stock.cad.build_solid(link.length_m, sec.outer_width_m,
                    sec.outer_height_m, sec.wall_thickness_m, kernel, link_frame=True)
            shoulder = prior.readiness.shoulder_geometry(arm,q)["shoulder_local_m"]
            if max(abs(a-b) for a,b in zip(shoulder,[0,.15,0],strict=True)) > 1e-12:
                raise ValueError("Unsupported shoulder placement")
            shapes = {(o,s):concept(kernel,height/2,150,o,s) for o,s in product(OFFSETS_MM, SECTIONS_MM)}
            catalog[design] = arm, solids, shapes
        arm, solids, shapes = catalog[design]
        frames = forward_kinematics(arm,q).link_transforms
        placed = {n:prior.stock.cad._place(s,frames[n],kernel) for n,s in solids.items()}
        for (offset,section), shape in shapes.items():
            bridge = prior.stock.cad._place(shape, frames["base_column"],kernel)
            hits = {n:prior.stock.cad.measure(bridge,link) for n,link in placed.items()}
            foot = hits["base_column"]
            clear = foot["distance_mm"] == 0 and foot["common_volume_mm3"] == 0 and all(
                v["status"]=="positive_gap" for n,v in hits.items() if n!="base_column")
            cases.append(dict(**{k:v for k,v in row.items() if k!="links"},offset_mm=offset,
                              section_mm=section, links=hits, endpoint_clear=clear))
    totals = Counter((c["height_mm"],c["offset_mm"],c["section_mm"]) for c in cases if c["endpoint_clear"])
    return dict(schema="daedalus.arch_shoulder_stanchions.v1",sources=dict([SOURCE,prior.stock.SOURCE,OFFSET_CONTROL]),
                previous_L_screen=previous["summaries"],
                assumptions="Fixed 10 mm square centered foot, height 10 mm, footprint on stock 50 mm². "
                "Stanchions lie at ±offset along local Z, with square sections and full lower and upper crossbars. "
                "Upper crossbar top-face center coincides with the shoulder. No housing, fastening, strength, continuous motion or hardware evidence.",
                summaries=[dict(height_mm=h,offset_mm=o,section_mm=s,clear_endpoints=totals[h,o,s],
                                total_endpoints=32) for h,o,s in product(prior.readiness.HEIGHTS_MM,
                                                                         OFFSETS_MM,SECTIONS_MM)],cases=cases)


if __name__ == "__main__":
    print(json.dumps(study(),indent=2,allow_nan=False))
