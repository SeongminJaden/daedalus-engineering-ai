"""Equivalent static bending at the forearm free end under prescribed rigid motion."""
import json

import numpy as np

from core.assembly import forward_kinematics
from core.materials import get_material
from .embodiment_fixture_distributed import loads
from .embodiment_fixture_wrench import DEVELOPMENT_IDS, IK_SHA256, ROOT, frozen, frozen_arms, load_paths, segment_samples
from .embodiment_fixture_stress import WRENCH_SHA256

DISTRIBUTED_SHA = "460228fe9e5d8efb87fc4fbd574c84b155c6a691ef844ce2c8233d4857809567"
TCP_SHA = "92f7e7f263f82a9fb1cf32504ec701d279208c047be5fe35d8131bb4e9b0d18f"
EX = np.array([1., 0., 0.])
NODES, WEIGHTS = np.polynomial.legendre.leggauss(3)


def tip_response(length, ei_y, ei_z, row, *, quadrature=False):
    f0, gradient, couple, force, moment = (np.asarray(row[key]) for key in (
        "force_at_root_n_m", "force_gradient_n_m2", "intrinsic_couple_nm_per_m",
        "distal_force_n", "distal_tip_moment_nm"))
    if quadrature:
        # Integrate the force and couple downstream of each cut before integrating curvature.
        x = (NODES + 1) * length / 2
        u = length - x
        s = x[:, None] + u[:, None] * (NODES + 1) / 2
        density = f0 + s[:, :, None] * gradient
        integrand = np.cross((s-x[:, None])[:, :, None] * EX, density) + couple
        cuts = moment + np.cross(u[:, None] * EX, force) + (integrand * WEIGHTS[None, :, None]).sum(axis=1) * u[:, None] / 2
        integral = (WEIGHTS @ cuts) * length / 2
        first = ((WEIGHTS * u) @ cuts) * length / 2
    else:
        # Cut moment as a cubic in remaining length u = L-x.
        coefficients = (moment, np.cross(EX, force) + couple,
                        np.cross(EX, f0 + length * gradient) / 2, -np.cross(EX, gradient) / 6)
        integral = sum(b * length**(k+1)/(k+1) for k,b in enumerate(coefficients))
        first = sum(b * length**(k+2)/(k+2) for k,b in enumerate(coefficients))
    rotation = np.array([0., integral[1]/ei_y, integral[2]/ei_z])
    displacement = np.array([0., first[2]/ei_z, -first[1]/ei_y])
    return rotation, displacement


def study():
    distributed = frozen("embodiment-fixture-distributed-v1.json", DISTRIBUTED_SHA)
    static = frozen("embodiment-fixture-tcp-v1.json", TCP_SHA)
    wrench = frozen("embodiment-fixture-wrench-v1.json", WRENCH_SHA256)
    paths = load_paths((ROOT/"embodiment-fixture-ik-v1.json").read_bytes())
    arms = {r:(c["design_sha256"],arm) for r,c,arm in frozen_arms()}
    cells = []
    for cell in distributed["cases"]:
        identity = {k:cell[k] for k in ("task_id","role","design_sha256","task_sha256","payload_kg")}
        if cell["task_id"] not in DEVELOPMENT_IDS:
            raise ValueError("Unexpected task")
        path = next(t for t in paths["tasks"] if t["task_sha256"] == cell["task_sha256"])
        design = next(d for d in path["designs"] if d["role"] == cell["role"])
        sha, arm = arms[cell["role"]]
        if sha != design["design_sha256"] or sha != cell["design_sha256"]:
            raise ValueError("Frozen design mismatch")
        if cell["status"] != "verified":
            cells.append(dict(**identity, status="unassessed"))
            continue
        ref = next(r for r in static["cases"] if all(r[k]==v for k,v in identity.items()))
        q = np.array([p["q_rad"] for p in design["waypoints"]])
        link = arm.link("forearm")
        section = link.genome.section_properties()
        modulus = get_material(link.genome.material_id).axial_modulus_pa()
        beam = (link.length_m, modulus * section.i_y_m4, modulus * section.i_x_m4)
        payload = (cell["payload_kg"], wrench["payload_center_tool_m"])
        static_errors = np.zeros(2)
        for p,knot in zip(q,ref["knots"],strict=True):
            r,d = tip_response(*beam, loads(arm,p,np.zeros_like(p),np.zeros_like(p),*payload))
            axes = forward_kinematics(arm,p).link_transforms["forearm"][:3,:3]
            static_errors = np.maximum(static_errors,[np.linalg.norm(r-knot["end_rotation_local_rad"]),
                                                       np.linalg.norm(axes@d-knot["end_translation_base_m"])])
        errors = np.zeros(2)
        peaks = {}
        count = 0
        for i,j,p,v,a in segment_samples(q,np.linspace(0.,2.,len(q)),8):
            row = loads(arm,p,v,a,*payload)
            for witness in cell["peaks"].values():
                if (i,j) == (witness["segment"],witness["subdivision"]):
                    if any(not np.allclose(row[k],witness[k],atol=1e-12,rtol=0) for k in row):
                        raise ValueError("Frozen distributed load differs")
            r,d = tip_response(*beam,row)
            rn,dn = tip_response(*beam,row,quadrature=True)
            errors = np.maximum(errors,[np.linalg.norm(r-rn),np.linalg.norm(d-dn)])
            for key,vector in (("rotation_rad",r),("displacement_m",d)):
                value = float(np.linalg.norm(vector))
                if key not in peaks or value > peaks[key]["value"]:
                    peaks[key] = dict(value=value, local_vector=vector.tolist(),segment=i,subdivision=j,
                                      time_s=2*(i+j/8)/(len(q)-1))
            count += 1
        if count != cell["sites"] or not np.all(np.maximum(errors,static_errors) < 1e-14):
            raise ValueError("Quadrature or gravity control disagrees")
        cells.append(dict(**identity,status="verified",sites=count,static_knots=len(q),peaks=peaks,
                          quadrature_error_rad_m=errors.tolist(),gravity_control_error_rad_m=static_errors.tolist()))
    return dict(schema="daedalus.fixture_curvature.v1",split="development",cases=cells,ik_sha256=IK_SHA256,
                distributed_sha256=DISTRIBUTED_SHA,static_tcp_sha256=TCP_SHA,wrench_sha256=WRENCH_SHA256,
                scope="Clamped uniform forearm, linear Euler–Bernoulli bending under instantaneous gravity and "
                      "prescribed rigid inertial loads. Free-end rotation and transverse displacement at sampled "
                      "times only. Excludes vibration, shear, axial deformation, twist, and downstream tool motion.")


if __name__ == "__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
