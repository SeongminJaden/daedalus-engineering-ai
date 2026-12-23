"""Audit the archived arch robot's shoulder mounting inputs without assigning geometry."""
import json

from . import embodiment_arch_shoulder_bridge as prior
from . import embodiment_joint_interface_input as interface

CONTRACT = ("embodiment-joint-interface-input-v1.json",
            "5992eeaa87afafcd4d9570d310fe4368ee1eeca596a0325a84cdaab903e23243")
INPUT_GROUPS = {
    "base_contact": "Assigned stock face and support footprint in column-local metres, face normal and edge limits.",
    "shoulder_contact": "Stationary mating part and revision, face datum and clocking relative to j2, contact profile and axial extents.",
    "retention": "Joining method and permitted fastening features on each face. If bolted: face-local hole centers, diameter, depth and engagement restrictions.",
    "joint_clearance": "Moving and stationary interface envelopes about the registered joint axis, permitted contact and excluded regions over joint travel.",
    "support_boundary": "Supported surfaces and constrained translations/rotations or stiffness on those surfaces, and how joint reactions transfer into stock.",
}


def study():
    fixed = prior.fixed
    audit = fixed.load(*prior.PARENT)
    routes = fixed.load(*prior.stock.SOURCE)
    contract = fixed.load(*CONTRACT)
    cases = {}
    for row in audit["cases"]:
        digest = row["design_sha256"]
        if digest in cases:
            continue
        route, = (r for r in routes["rows"] if (r["pair_id"], r["mode"]) == (row["pair_id"],row["mode"]))
        arm = fixed.bc._changed_forearm_length(fixed.bc.build_arm(), route["forearm_change_m"])
        arm.tool_offset_m += routes["extension_local_x_m"]
        column = arm.link("base_column")
        column.genome.section.outer_height_m = row["height_mm"]/1000
        if fixed.bc._digest(arm.model_dump(mode="json")) != digest:
            raise ValueError("Shoulder design identity differs")
        joint, = (j for j in arm.joints if j.parent == column.name and j.child == "upper_arm")
        geometry = prior.readiness.shoulder_geometry(arm,[0.]*arm.dof)
        if geometry != {k:row["sites"][0][k] for k in geometry}:
            raise ValueError("Stock/joint frame differs from pinned audit")
        if digest == contract["design_sha256"] or any(e["joint"] == joint.name for e in contract["endpoints"].values()):
            raise ValueError("Review previously unmatched interface contract")
        cases[digest] = dict(height_mm=row["height_mm"],parent_design_sha256=row["parent_design_sha256"],
                            column=column.model_dump(mode="json"), joint=joint.model_dump(mode="json"),
                            shoulder_to_stock_mm=geometry["shoulder_to_outer_box_m"]*1000,
                            mount_inputs=dict.fromkeys(INPUT_GROUPS))
    return dict(schema="daedalus.arch_shoulder_mount_readiness.v1",
                sources=dict([prior.PARENT,prior.stock.SOURCE,CONTRACT]),
                frame="Column vectors; j2 origin maps joint-local metres into base_column at zero angle. "
                      "Its axis is expressed in that origin frame. Stock length is +X, height Y and width Z.",
                existing_forearm_contract=dict(design_sha256=contract["design_sha256"],
                    joints=[e["joint"] for e in contract["endpoints"].values()],
                    reusable_input_fields=list(interface.Inputs.model_fields)),
                required_evidence=INPUT_GROUPS, cases=cases, status="missing_design_specific_mount_inputs",
                source_scope="The registered assembly contains joint frames and hollow-stock genomes. The "
                "forearm endpoint draft, topology actuator faces and chosen floor-mount pattern belong to "
                "other interfaces or representations. No placed shoulder mating surfaces or mechanical "
                "constraints are attached to these six design records. Concept CAD contacts are not assigned interfaces.")


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, allow_nan=False))
