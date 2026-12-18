"""Propagate instantaneous forearm bending to the tool on frozen development motions."""
import json

import numpy as np

from core.assembly import forward_kinematics
from core.materials import get_material
from .embodiment_fixture_curvature import TCP_SHA, tip_response
from .embodiment_fixture_distributed import loads
from .embodiment_fixture_stress import WRENCH_SHA256
from .embodiment_fixture_tcp import propagate
from .embodiment_fixture_wrench import DEVELOPMENT_IDS, IK_SHA256, ROOT, frozen, frozen_arms, load_paths, segment_samples

CURVATURE_SHA = "20901cac833ae393d96796718511b3a450cf2a48646cd42a7cb854d951241e10"


def paired(end, tool, motion_response, gravity_response):
    motion, gravity = [propagate(end, tool, displacement, rotation)
                       for rotation, displacement in (motion_response, gravity_response)]
    difference = np.subtract(motion["linear_tool_displacement_base_m"], gravity["linear_tool_displacement_base_m"])
    return dict(motion=motion, gravity=gravity, difference_base_m=difference.tolist(),
                difference_m=float(np.linalg.norm(difference)),
                magnitude_change_m=motion["linear_tool_displacement_m"]-gravity["linear_tool_displacement_m"])


def study():
    archive = frozen("embodiment-fixture-curvature-v1.json", CURVATURE_SHA)
    tcp = frozen("embodiment-fixture-tcp-v1.json", TCP_SHA)
    wrench = frozen("embodiment-fixture-wrench-v1.json", WRENCH_SHA256)
    paths = load_paths((ROOT/"embodiment-fixture-ik-v1.json").read_bytes())
    arms = {r:(c["design_sha256"],arm) for r,c,arm in frozen_arms()}
    cells = []
    for cell in archive["cases"]:
        identity = {k:cell[k] for k in ("task_id","task_sha256","role","design_sha256","payload_kg")}
        if cell["task_id"] not in DEVELOPMENT_IDS:
            raise ValueError("Unexpected task")
        path = next(t for t in paths["tasks"] if (t["task_id"],t["task_sha256"])==(cell["task_id"],cell["task_sha256"]))
        design = next(d for d in path["designs"] if d["role"]==cell["role"])
        sha,arm = arms[cell["role"]]
        if not sha==cell["design_sha256"]==design["design_sha256"]:
            raise ValueError("Frozen design mismatch")
        if cell["status"]!="verified":
            cells.append(dict(**identity,status="unassessed"))
            continue
        static = next(c for c in tcp["cases"] if all(c[k]==v for k,v in identity.items()))
        q = np.array([p["q_rad"] for p in design["waypoints"]])
        link = arm.link("forearm")
        section = link.genome.section_properties()
        modulus = get_material(link.genome.material_id).axial_modulus_pa()
        beam = (link.length_m, modulus*section.i_y_m4, modulus*section.i_x_m4)
        payload = (cell["payload_kg"],wrench["payload_center_tool_m"])
        peaks = {}
        finite_error = 0.
        sites = 0
        for i,j,p,v,a in segment_samples(q,np.linspace(0.,2.,len(q)),8):
            fk = forward_kinematics(arm,p)
            end = fk.link_transforms["forearm"].copy()
            end[:3,3] += end[:3,0]*link.length_m
            motion = tip_response(*beam,loads(arm,p,v,a,*payload))
            gravity = tip_response(*beam,loads(arm,p,np.zeros_like(v),np.zeros_like(a),*payload))
            for key,vector in zip(("rotation_rad","displacement_m"),motion):
                witness = cell["peaks"][key]
                if (i,j)==(witness["segment"],witness["subdivision"]) and not np.allclose(
                        vector,witness["local_vector"],atol=1e-16,rtol=0):
                    raise ValueError("Frozen curvature witness mismatch")
            row = paired(end,fk.tool,motion,gravity)
            if j in (0,8):
                knot = static["knots"][i+j//8]
                if not np.allclose(row["gravity"]["linear_tool_displacement_base_m"],
                                   knot["linear_tool_displacement_base_m"],atol=1e-16,rtol=0):
                    raise ValueError("Frozen gravity tool discrepancy")
            finite_error = max(finite_error,*(row[k]["linear_vs_finite_error_m"] for k in ("motion","gravity")))
            for key,value in (("motion_m",row["motion"]["linear_tool_displacement_m"]),
                              ("gravity_m",row["gravity"]["linear_tool_displacement_m"]),
                              ("difference_m",row["difference_m"])):
                if key not in peaks or value>peaks[key]["value"]:
                    peaks[key] = dict(value=value,segment=i,subdivision=j,time_s=2*(i+j/8)/(len(q)-1),**row)
            sites += 1
        if sites!=cell["sites"]:
            raise ValueError("Development site count mismatch")
        cells.append(dict(**identity,status="verified",sites=sites,peaks=peaks,max_linear_vs_finite_m=finite_error))
    return dict(schema="daedalus.fixture_tool_motion.v1",split="development",cases=cells,
                curvature_sha256=CURVATURE_SHA,gravity_tcp_sha256=TCP_SHA,ik_sha256=IK_SHA256,wrench_sha256=WRENCH_SHA256,
                scope="Instantaneous equivalent static bending of the clamped forearm. Downstream members follow "
                      "its free end rigidly at each sampled configuration. Finite rotation checks only the "
                      "propagation. No elastic vibration, joint compliance or closed-loop tracking prediction.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
