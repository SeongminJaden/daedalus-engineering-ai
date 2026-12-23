"""Bounded base-stock outer-height screen on pinned hollow-stock endpoint intersections."""
import json
import numpy as np

from core.assembly import forward_kinematics
from . import embodiment_independent_stock_contact as cad

SOURCE = ("embodiment-independent-stock-contact-v1.json","7c917fc475caeb3e60bd1d71aef083d96b9b67cafbbd99b76601dc171f73b9f3")
HEIGHTS_MM = (90,120,150,180,210)


def study():
    source = cad.previous.route.design.prior.load(*SOURCE)
    bc = cad.previous.route.design.prior.clone.bc
    kernel = cad.require_kernel()
    if kernel.name != "build123d":
        raise RuntimeError("Expected build123d/OpenCascade")
    trials = []
    for height in HEIGHTS_MM:
        cases = []
        for c in source["cases"]:
            original = bc._changed_forearm_length(bc.build_arm(),c["forearm_change_m"])
            if bc._digest(original.model_dump(mode="json")) != c["design_sha256"]:
                raise ValueError("Parent design changed")
            arm = original.model_copy(deep=True)
            arm.link("base_column").genome.section.outer_height_m = height/1000
            solids = {}
            for name in cad.PAIR:
                link = arm.link(name)
                sec = link.genome.section
                solids[name] = cad.build_solid(link.length_m,sec.outer_width_m,sec.outer_height_m,
                                               sec.wall_thickness_m,kernel,link_frame=True)
            rows = []
            for old in c["endpoints"]:
                q = old["q_rad"]
                fk, check = (forward_kinematics(a,q) for a in (arm,original))
                if (not np.array_equal(fk.tool,check.tool) or any(not np.array_equal(fk.link_transforms[n],
                        check.link_transforms[n]) for n in fk.link_transforms)):
                    raise ValueError("Changed FK frames at archived state")
                measured = cad.measure(*[cad._place(solids[n],fk.link_transforms[n],kernel) for n in cad.PAIR])
                if height == HEIGHTS_MM[0] and any(measured[k] != old[k] for k in measured):
                    raise ValueError("Nominal B-rep replay differs")
                rows.append(dict(endpoint=old["endpoint"],q_sha256=bc._digest(q),**measured))
            cases.append(dict(parent_design_sha256=c["design_sha256"],design_sha256=bc._digest(arm.model_dump(mode="json")),
                              forearm_change_m=c["forearm_change_m"],base_stock_mass_kg=arm.link("base_column").mass_kg(2700.),
                              modeled_links_mass_kg=arm.total_mass_kg(2700.),endpoints=rows))
        passed = all(r["status"]=="positive_gap" for c in cases for r in c["endpoints"])
        trials.append(dict(base_outer_height_mm=height,all_eight_separated=passed,cases=cases))
        if passed:
            break
    return dict(schema="daedalus.independent_base_height.v1",source_sha256=SOURCE[1],
                ordered_route_sha256=source["ordered_route_sha256"],route_file_sha256=source["route_file_sha256"],
                planned_height_grid_mm=HEIGHTS_MM,first_passing_tested_height_mm=height if passed else None,
                stock_density_kg_m3=2700.,trials=trials,scope="Synthetic outer-height change only; original "
                "90 mm base width and 5 mm wall retained. Enlarging the opening can separate hollow stock while "
                "outer envelopes overlap. Eight endpoints of one pair only; intermediate poses, other pairs, "
                "joint supports and packaging, stiffness, dynamics and physical pedestal orientation unassessed.")


if __name__ == "__main__":
    print(json.dumps(study(),indent=2,allow_nan=False))
