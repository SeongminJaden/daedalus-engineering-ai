"""Audit archived forearm blank endpoints against the selected arm's joint frames."""
import hashlib
import json

import numpy as np

from core.assembly import forward_kinematics
from . import embodiment_heldout_forearm_cad as cad
from . import embodiment_heldout_policy_structure as structure

MANIFEST_SHA = "fea95b71440150b3f9dfbcc4fd3de68fbf6a1e2c1aa54ce1b1f42e9c37050bef"


def frames(arm, blank):
    pose = forward_kinematics(arm, np.zeros(len(arm.actuated_joints())))
    forearm = pose.link_transforms["forearm"]
    ends = {}
    for index, end in enumerate(("proximal", "distal")):
        joint, = (j for j in arm.joints if
                  (j.child if end == "proximal" else j.parent) == "forearm")
        frame = np.linalg.solve(forearm, pose.link_transforms[joint.child])
        face_center = [blank["readback"]["bounds_m"][index][0], 0., 0.]
        if not np.allclose(frame[:3, 3], face_center, atol=1e-10, rtol=0):
            raise ValueError(f"{end} joint origin differs from the blank face center")
        axis = forearm[:3, :3].T @ pose.joint_axes[joint.name]
        ends[end] = dict(joint=joint.model_dump(mode="json"), joint_frame_in_forearm_at_zero=frame.tolist(),
                         axis_in_forearm=axis.tolist(), blank_face_center_m=face_center,
                         missing_design_inputs=["mating component identity and housing/output face",
                             "mating face transform relative to joint (offset and clocking)",
                             "attachment profile and axial stock extent",
                             "shaft/pilot or bearing seat diameter and depth, if applicable",
                             "fastening pattern, hole diameters and depths, if applicable"])
    return ends


def audit():
    manifest = (cad.OUTPUT / "manifest.json").read_bytes()
    if hashlib.sha256(manifest).hexdigest() != MANIFEST_SHA:
        raise ValueError("Blank manifest digest mismatch")
    blank = json.loads(manifest)
    if hashlib.sha256((cad.OUTPUT / blank["step_file"]).read_bytes()).hexdigest() != blank["step_sha256"]:
        raise ValueError("Blank STEP digest mismatch")
    parent = cad.load(*structure.SOURCE)
    case, = (c for c in parent["cases"] if c["design_sha256"] == blank["source_design_sha256"])
    base = structure.retarget.bc
    arm = structure.section_arm(base._changed_forearm_length(base.build_arm(), case["forearm_change_m"]),
                                (blank["outer_width_m"]*1000, blank["outer_height_m"]*1000,
                                 blank["wall_thickness_m"]*1000))
    if cad._digest(arm.model_dump(mode="json")) != blank["design_sha256"]:
        raise ValueError("Reconstructed selected design digest mismatch")
    return dict(schema="daedalus.heldout_interface_readiness.v1", design_sha256=blank["design_sha256"],
                source_design_sha256=case["design_sha256"], retarget_sha256=structure.SOURCE[1],
                pareto_sha256=blank["pareto_sha256"], blank_manifest_sha256=MANIFEST_SHA,
                blank_step_sha256=blank["step_sha256"], forearm=arm.link("forearm").model_dump(mode="json"),
                endpoints=frames(arm, blank), status="joint_frames_verified_interface_geometry_missing",
                assembled_step=None, interface_volume_m3=None, assembled_mass_kg=None,
                basis="The pinned arm defines tube stock and two revolute joints. The blank STEP contains "
                      "only that stock. Catalog face patterns and topology flanges in the separate manipulator "
                      "design pipeline have no mounting part or placement assignment in the pinned arm.")


if __name__ == "__main__":
    print(json.dumps(audit(), sort_keys=True, indent=2, allow_nan=False))
