"""Registered offset tool wrench on archived local extended-TCP correction states."""
import json

import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_arch_tcp_path_load as prior
from . import embodiment_arch_tcp_compliance as beam

PARENT = ("embodiment-arch-tcp-path-load-v1.json",
          "2b3994cf46bf25acf1470758eda33aad927f1a2ee960c4c35c57b242898dfc24")
WRENCH = ("embodiment-arch-three-limits-v1.json",
          "8b7efdf16a34e07dd3650468155e5d9b6959d4bab1d3595c5ac268bea80ade01")


def response(arm, pose, wrench):
    force = np.asarray(wrench["force_n"])
    offset = np.asarray(wrench["offset_from_tcp_m"])
    couple = np.asarray(wrench["free_couple_nm"])
    local_f, local_m = beam.archive.root_wrench(pose, wrench["frame"], force, couple, offset)
    link = arm.link("forearm")
    stress = beam.archive.stresses(link, local_f, local_m)
    root, tcp = pose.link_transforms["forearm"], pose.tool_position()
    rot = pose.tool[:3,:3]
    pure_m = rot @ (couple + np.cross(offset, force))
    angle = prior.wall.drift.response(link, root[:3,:3], pure_m)
    midspan = root[:3,3] + root[:3,0] * link.length_m / 2
    displacement = (beam.compliance(link, root, tcp) @ (rot @ force)
                    + np.cross(angle["rotation_vector_base_rad"], tcp - midspan))
    return dict(root_force_local_n=local_f.tolist(), root_moment_local_nm=local_m.tolist(),
                peak_von_mises_pa=stress["peak_von_mises_pa"], tcp_displacement_base_m=displacement.tolist(),
                tcp_displacement_m=float(np.linalg.norm(displacement)))


def study():
    load = prior.budget.base.fixed.load
    bc = prior.budget.base.fixed.bc
    parent = load(*PARENT)
    trace = load(*prior.PATH)
    protocol = load(*prior.budget.diagnostic.SOURCE)
    scenario = load(*WRENCH)["lineage"]
    wrench = {k:scenario[k] for k in ("frame", "force_n", "free_couple_nm", "offset_from_tcp_m")}
    paths = {(r["pair_id"],r["site"]):r for r in trace["rows"]}
    cache = {}
    rows = []
    for old in parent["rows"]:
        path = paths[old["pair_id"],old["site"]]
        arm = bc._changed_forearm_length(bc.build_arm(), path["forearm_change_m"])
        arm.tool_offset_m += protocol["extension_local_x_m"]
        arm = prior.wall.section_arm(arm, (50,70,old["wall_mm"]))
        design = bc._digest(arm.model_dump(mode="json"))
        if design != old["section_design_sha256"] or path["design_sha256"] != old["motion_design_sha256"]:
            raise ValueError("Design mismatch")
        case, = (c for c in path["cases"] if c["cap_rad"] == .20)
        trial = case["results"][old["mode"]]
        states = [(path["seed_rad"], None)] + [(u["q_after_rad"],u["achieved_m"]) for u in trial["updates"]]
        samples = []
        for (q, xyz), witness in zip(states, old["samples"], strict=True):
            digest = bc._digest(q)
            pose = forward_kinematics(arm, q)
            if digest != witness["q_sha256"] or (xyz is not None and pose.tool_position().tolist() != xyz):
                raise ValueError("Joint state or extended TCP position mismatch")
            key = design, digest
            if key not in cache:
                cache[key] = response(arm, pose, wrench)
            samples.append(dict(q_sha256=digest, **cache[key]))
        peaks = {}
        for metric in ("peak_von_mises_pa", "tcp_displacement_m"):
            index = max(range(len(samples)), key=lambda i: samples[i][metric])
            peaks[metric] = dict(value=samples[index][metric], update=index)
        rows.append(dict(**{k:v for k,v in old.items() if k not in ("samples","peaks")},
                         samples=samples, peaks=peaks))
    return dict(schema="daedalus.arch_tcp_path_wrench.v1", sources=dict([PARENT, WRENCH, prior.PATH,
                prior.budget.diagnostic.SOURCE]), wrench=wrench, split=trace["split"], rows=rows,
                scope="Only the source tool-frame load is transferred. Same rigid joint samples for all walls. "
                      "Displacement is at the extended TCP; offset force contributes its free moment there. "
                      "Incremental linear axial, bending and closed-cell torsion; no gravity, transverse-shear "
                      "deformation, dynamics, material allowable, continuous-path or hardware assessment.")


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, allow_nan=False))
