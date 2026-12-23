"""Static forearm response at frozen arch updates and interpolated quarter points."""
import json
import math

import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_arch_stock_interiors as path
from . import embodiment_arch_tcp_path_wrench as registered

INTERIOR = ("embodiment-arch-stock-interiors-v1.json",
            "65fea1b525c4b9395a3ffa18174d7527d68facb0fc6f8f65ef6fe645ea36f66a")
METRICS = ("peak_von_mises_pa","forearm_tip_displacement_m","tcp_displacement_m")


def coefficients(link):
    """Six local unit loads: tip compliance by reciprocity; signed root corner and shear stresses."""
    end = np.array([link.length_m,0.,0.])
    flex = np.zeros((6,6))
    flex[:3,:3] = registered.beam.compliance(link,np.eye(4),end)
    stress = []
    for i, unit in enumerate(np.eye(6)):
        values = registered.beam.archive.stresses(link,unit[:3],unit[3:])
        stress.append([*values["corner_normal_pa"], values["signed_torsion_shear_pa"]])
        if i >= 3:
            angle = registered.prior.wall.drift.response(link,np.eye(3),unit[3:])["rotation_vector_local_rad"]
            flex[3:,i] = angle
            flex[:3,i] = np.cross(angle,end/2)
    flex[3:,:3] = flex[:3,3:].T
    return flex, np.asarray(stress).T


def demand(arm, pose, wrench, coeff):
    force, moment = registered.beam.archive.root_wrench(pose,wrench["frame"],wrench["force_n"],
                                                        wrench["free_couple_nm"],wrench["offset_from_tcp_m"])
    link = arm.link("forearm")
    root = pose.link_transforms["forearm"]
    end = np.array([link.length_m,0.,0.])
    lever = root[:3,:3].T @ (pose.tool_position()-root[:3,3]) - end
    displacement = coeff[0] @ np.r_[force,moment-np.cross(end,force)]
    tcp = root[:3,:3] @ (displacement[:3] + np.cross(displacement[3:],lever))
    normal_and_shear = coeff[1] @ np.r_[force,moment]
    return dict(peak_von_mises_pa=math.hypot(max(abs(normal_and_shear[:4])),math.sqrt(3)*normal_and_shear[4]),
                forearm_tip_displacement_m=float(np.linalg.norm(displacement[:3])),tcp_displacement_m=float(np.linalg.norm(tcp)),
                tcp_displacement_base_m=tcp.tolist())


def study():
    stock = path.prior.height.baseline
    fixed = stock.local.base.fixed
    bc = fixed.bc
    src = fixed.load(*INTERIOR)
    base = fixed.load(*path.prior.height.SOURCE)
    motion = fixed.load(*stock.SOURCE)
    template = fixed.load(*registered.WRENCH)["lineage"]
    wrench = {k:template[k] for k in ("frame","force_n","free_couple_nm","offset_from_tcp_m")}
    zero = dict(wrench,force_n=[0.]*3,free_couple_nm=[0.]*3)
    paired, rows, designs = {}, [], {}
    for route, raw in zip(src["routes"],motion["rows"],strict=True):
        if route["pair_id"] != raw["pair_id"] or route["mode"] != raw["mode"]:
            raise ValueError("Route identity differs")
        arm = bc._changed_forearm_length(bc.build_arm(),raw["forearm_change_m"])
        arm.tool_offset_m += motion["extension_local_x_m"]
        if bc._digest(arm.model_dump(mode="json")) != raw["design_sha256"]:
            raise ValueError("Motion arm differs")
        arm.link("base_column").genome.section.outer_height_m = src["candidate_height_mm"]/1000
        ident = bc._digest(arm.model_dump(mode="json"))
        if ident != route["design_sha256"]:
            raise ValueError("Stock design differs")
        if ident not in designs:
            models = {}
            for gauge in (2,4):
                variant = registered.prior.wall.section_arm(arm,(50,70,gauge))
                sha = bc._digest(variant.model_dump(mode="json"))
                if gauge == 4 and sha != ident:
                    raise ValueError("Reference wall differs")
                models[gauge] = variant, sha, coefficients(variant.link("forearm"))
            designs[ident] = models
        refs = []
        for i, seg in enumerate(route["segments"]):
            sequence = ([("recorded",seg["start"])] if i == 0 else []) + [
                ("interior",k) for k in seg["interior"]] + [("recorded",seg["end"])]
            for kind, key in sequence:
                refs.append(key)
                if key in paired:
                    continue
                origin = (src["interiors"] if kind == "interior" else base["poses"])[key]
                q = origin["q_rad"]
                expected = ident if kind == "interior" else raw["design_sha256"]
                if origin["design_sha256"] != expected or bc._digest([expected,q]) != key:
                    raise ValueError("Pose or reference design mismatch")
                ref = forward_kinematics(arm,q)
                results = {}
                for gauge,(variant,sha,coeff) in designs[ident].items():
                    pose = forward_kinematics(variant,q)
                    if not np.array_equal(ref.tool,pose.tool) or any(not np.array_equal(v,pose.link_transforms[n])
                            for n,v in ref.link_transforms.items()):
                        raise ValueError("Section substitution changed archived frames")
                    results[str(gauge)] = dict(design_sha256=sha,load=demand(variant,pose,wrench,coeff),
                                               zero=demand(variant,pose,zero,coeff))
                paired[key] = dict(kind=kind,source_design_sha256=ident,q_sha256=bc._digest(q),walls=results)
        rows.append(dict(pair_id=route["pair_id"],mode=route["mode"],forearm_change_m=raw["forearm_change_m"],
                         design_sha256=ident,task_id=raw["task"]["task_id"],ordered_pose_ids=refs))
    return dict(schema="daedalus.arch_interior_wrench.v1",sources=dict([INTERIOR,path.prior.height.SOURCE,
                stock.SOURCE,registered.WRENCH]),wrench=wrench,zero_wrench=zero,poses=paired,routes=rows,
                scope="Incremental static response of a clamped, uniform hollow forearm with rigid distal links. "
                      "Recorded joints and quarter-point joint interpolation. Unchanged FK across wall variants. "
                      "No structural feedback, inertia, gravity, allowables, fabrication or hardware inference.")


if __name__ == "__main__":
    print(json.dumps(study(),indent=2,allow_nan=False))
